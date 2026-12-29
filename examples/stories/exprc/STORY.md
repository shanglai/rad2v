# The story of `exprc`

Rendered by rad2v 0.7.0 from the viz file (`rad2v/0.6`), from facts alone: no language model was used. Crates: `examples/exprc`, `examples/exprc/cli`. Every line ends with the ids of the facts it words; the fact index at the end lists them. Quoted comments, README lines and definitions are the project authors' own text, under the license their files state.

## 1. The story, top-down

**`exprc`**: "This example is a compiler from a small expression language to x86 Linux executables, written in Rattle and proven correct against our formal model of x86 processors. …" (author's words) [A9]

- Its README (`examples/exprc/README.md`) has 5 section(s). Each opens to its authors' own text, whole. [R396]

<details>
<summary>"The Top-Level Theorem" (<code>README.md:11</code>)</summary>

The section "The Top-Level Theorem" of `examples/exprc/README.md`, lines 11 to 43, word for word (author's words): [R396]

````markdown
## The Top-Level Theorem

Defining correctness of a compiler requires defining what a source program means. We define the semantics of the language with an interpreter, which is ordinary Rattle code in `src/expr.rt` and `src/lib.rt`.

```rattle
pub fn eval(&self) -> u64
    ensures { word result ≡ twin.eval self.now }
{
    match self {
        Expr::Const(n) => n.cast_unsigned(),
        Expr::Un(op, operand) => op.eval(operand.eval()),
        Expr::Bin(op, left, right) => op.eval(left.eval(), right.eval()),
    }
}

pub fn interpret(expr: &Expr) -> String
    ensures { result ≡ twin.interpret expr.now }
{
    let mut text = expr.eval().cast_signed().to_string();
    text.push('\n');
    text
}
```

The correctness theorem is then the contract of `compile`. It states that the generated file prints exactly what the interpreter returns. The crate is marked `#![total]`, so `compile` is additionally proven to terminate and to never panic. The only way for compilation to fail is to run out of heap or stack memory.

```rattle
pub fn compile(expr: Expr) -> Vec<u8>
    ensures { Prints result (twin.interpret expr) }
{
    link(&evaluate(expr))
}
```
````

</details>

<details>
<summary>"Connecting Rattle to AnTT" (<code>README.md:45</code>)</summary>

The section "Connecting Rattle to AnTT" of `examples/exprc/README.md`, lines 45 to 80, word for word (author's words): [R396]

````markdown
## Connecting Rattle to AnTT

Contracts are written in AnTT, and cannot yet call Rattle functions directly. Instead, each function that a contract needs has a *twin* in `specs/Twins.antt`, written over types that Rattle generates from the source enums. We admit that this duplication is a little ugly.

```antt
abbrev pub eval : Expr → U64
eval (Const n) = bits n
eval (Un op e) = UnOp-eval op (eval e)
eval (Bin op left right) = BinOp-eval op (eval left) (eval right)

abbrev pub interpret : Expr → List ℕ
interpret e = line (eval e)
```

Importantly, the twins do not need to be trusted. The contract of `interpret` states that it returns `twin.interpret`, and the contract of `compile` states that the file prints `twin.interpret`. If the twin disagreed with the interpreter on any expression, the first contract would fail to prove, so the Rattle code remains the source of truth.

Rattle lifts each contract into proof obligations named after the source function. Concretely, the compiler generates the following obligation for `interpret` (abridged), with one entry per call in the body that contains the contract of the callee.

```text
args : { expr : RefValue expr-Expr-Value; }
eval : { result : ℕ; ensures : { value : ⟦word result ≡ twin.eval self.now⟧ … }; range : eval.result < (2 ^ 64); }
cast_signed : { result : ℤ; ensures : … }
to_string-text : { result : string-String-Value; ensures : … }
push : { result : ⊤; ensures : { value : ⟦self.new ≡ self.old ++ specs.utf8.encode character⟧ … } }
goal returns : ⟦result ≡ twin.interpret expr.now⟧
```

The obligation is discharged in `proofs/Compile.antt` by rewriting with each of these contracts in turn. Obligations without a hand-written proof, such as the one for `eval`, are discharged by a default tactic.

```antt
pub interpret-returns : needs.interpret-returns-goal
interpret-returns it =
    let value = back it.eval.result it.eval.range in
    rw (it.push.ensures.value, it.to_string-text.ensures.value, it.cast_signed.ensures.value,
      sym it.eval.ensures.value, value)
```
````

</details>

<details>
<summary>"Connecting to the x86 Model" (<code>README.md:82</code>)</summary>

The section "Connecting to the x86 Model" of `examples/exprc/README.md`, lines 82 to 102, word for word (author's words): [R396]

````markdown
## Connecting to the x86 Model

It remains to define what it means for a file to print a string. We do not define any machine semantics in this example: `Prints` in `specs/Process.antt` is an instance of `Correct` from the user-level x86 model, which covers loading the ELF file, decoding and executing instructions, and servicing system calls. However Linux loads the file, every fair execution writes the text to standard output, performs no other visible action, and exits with status zero.

```antt
pub record Ready (host : Host) (launch : Launch) : Type 0 where
  pub settings_valid : Settings.valid host.settings ≡ true
  pub launch_valid : Launch-valid launch ≡ true
  pub may_write : Passes launch.seccomp Sysno.write
  pub may_exit : Passes launch.seccomp Sysno.exit_group
  pub output_open : 1 ∈ launch.descriptors

abbrev pub Prints : (executable text : List Nat) → Type 0
Prints executable text =
    (host : Host) (launch : Launch)
    → Ready host launch
    → Correct x86Isa host Allocator.any Scope-alone writes_succeed (file executable) launch
        λ _ trace status. Wrote text trace × (status ≡ exited 0)
```

The assumptions about the environment are explicit in this statement. `Ready` describes how the process is launched, and `writes_succeed` is an environment where writes to standard output never fail and nothing else, such as a signal, interferes with the process.
````

</details>

<details>
<summary>"Structure of the Proof" (<code>README.md:104</code>)</summary>

The section "Structure of the Proof" of `examples/exprc/README.md`, lines 104 to 130, word for word (author's words): [R396]

````markdown
## Structure of the Proof

A caller only sees the contracts of the functions it calls, so the proof decomposes along the passes of the compiler. `evaluate` emits code that leaves the value of the expression in `rax`, and `link` turns any such code into an executable that prints the value. The theorem follows by composing the two.

```rattle
pub fn evaluate(expr: Expr) -> Vec<u8>
    ensures { Computes result (twin.eval expr) }

pub fn link(body: &[u8]) -> Vec<u8>
    ensures { (value : U64) → Computes body.now value → Prints result (line value) }
```

Below these, each function that emits code has a contract describing what that code does when executed, stated as a Hoare triple over runs of the model (`specs/Machine.antt`). At the bottom, `encode` is proven against the decoder of the model: every modeled processor decodes the emitted bytes as the intended instruction.

```rattle
fn push_char(c: u8) -> Vec<u8>
    ensures runs {
        Triple (λ _. ⊤) result 1 λ before after.
          (after.stack ≡ slot c ∷ before.stack)
          × (rax after ≡ rax before)
          × (after.trace ≡ before.trace)
    }
    ensures size { length result ≤ 11 }
{
    assemble(&[MovImm(Rdx, c as u64), Push(Rdx)])
}
```
````

</details>

<details>
<summary>"What is Trusted" (<code>README.md:132</code>)</summary>

The section "What is Trusted" of `examples/exprc/README.md`, lines 132 to 134, word for word (author's words): [R396]

```markdown
## What is Trusted

To believe the theorem, a reader needs to read `src/lib.rt`, `src/expr.rt` and `specs/Process.antt` . The command-line driver, which parses the input and writes the output file is proven memory-safe, but has no functional contracts. The [threat model](../../docs/THREAT_MODEL.md) lists what every Rattle proof trusts.
```

</details>

- `exprc` is a workspace of 2 crates: 1 program(s) and 1 library crate(s), with 41 functions, not counting closures and what macros expand to. [R397]
- Proof: of this workspace's 2 crates, 2 have a verdict and 0 do not. By the calls that rad2v resolved, its functions also use code outside this project that has a verdict of its own in this evidence: Rattle's library crates `alloc` (20 functions), `core` (9 functions), `std` (2 functions). [S64, S65, S66, S67, S68]

### The crates, and what each is for

- `cli` (program): "Reads an expression, and writes an executable. This crate is proved safe, and has no contracts." (author's words) It uses `exprc`. [A1, K1]
- `exprc` (library): "A compiler from expressions to Linux programs for x86. The theorem is the contract of `compile`. A contract can't call a function `f`, so it names `twin.f`, which the contract of `f` ties to what `f` returns." (author's words) [A7, K2]

### Where it starts

- Program `cli`: its process goes through 37 function(s) in crates `cli` → `exprc`; 5 of their calls lead to nothing that rad2v resolved, so there may be more. It may never end. [F32, R315, X274]
- Other code can start at 10 public function(s) of the library crates `exprc`; each is a process of its own. [R398, K2]

### What the programs call in other crates, and what that promises

- `compile` of `exprc`: When it returns: "If writes succeed, every fair run prints the text, does nothing else and exits with zero." (author's words, on `Prints`). Here `executable` is `result` and `text` is `twin.interpret expr`. [C24, D24, A23, F21]

<details>
<summary>The formula of <code>Prints</code>, unfolded once</summary>

`compile` of `exprc`: When it returns: for every `host` of `Host`, every `launch` of `Launch`, if `Ready host launch` holds, then `Correct x86Isa host Allocator.any Scope-alone writes_succeed (file result) launch λ _ trace status. Wrote (twin.interpret expr) trace × (status ≡ exited 0)` holds (`Prints` unfolded once). [C24, D24, D23, F21]

</details>

- `twin.interpret` is what the function `interpret` returns, by its contract ("What a compiled program should print.", author's words). By definition, `interpret e` is `line (eval e)`, where `line` is "The number, and a line feed." (author's words), and `eval` is what the function `expr::Expr::eval` returns, read as `word result`, by its contract. [D23, F20, C23, A17, D26, A24, D13, F18, C22]
- `compile` of `exprc` ends on every run, and never panics. It is made of `evaluate::evaluate`, `link::link`. [R207, R208, X174, X175]
- Without an `ensures` clause: `exprc: expr::free`. [F19]

### Each process, crate by crate

<details>
<summary><code>cli</code>: 1 process (<code>main</code>), 10 functions</summary>

#### Process `main`

- `main` is made of `read_input`, `parse::parse`, `write_all`, `compile`. [X237, X238, X239, X240, X242, X241]
- `main` calls `read_input()` once, unguarded, and binds its result to `Ok(text)`. [X237]
- `main` ends with `IO_FAILED` when `read_input()` does not match `Ok(text)`. [X243]
- `main` calls `parse(&text)` when `read_input()` matches `Ok(text)`, and binds its result to `Some(expr)`. [X238]
- `main` calls `write_all(MESSAGES, b"usage: echo 1 2 add 7 mul neg | cli > program\n")` when `read_input()` matches `Ok(text)`, when `parse(&text)` does not match `Some(expr)`, and does not use its result (`MESSAGES` is `2` (`examples/exprc/cli/src/main.rt:14`)). [X239, V120]
- `main` calls `write_all(…)` when `read_input()` matches `Ok(text)`, when `parse(&text)` does not match `Some(expr)`, and does not use its result. [X240]
- `main` ends with `BAD_SYNTAX` when `read_input()` matches `Ok(text)`, when `parse(&text)` does not match `Some(expr)`. [X244]
- `main` calls `compile(expr)` when `read_input()` matches `Ok(text)`, when `parse(&text)` matches `Some(expr)`, in the argument `&compile(expr)` of `write_all`. [X241]
- `main` calls `write_all(OUTPUT, &compile(expr))` when `read_input()` matches `Ok(text)`, when `parse(&text)` matches `Some(expr)`, as the scrutinee of `match write_all(OUTPUT, &compile(expr))` (`OUTPUT` is `1` (`examples/exprc/cli/src/main.rt:13`)). [X242, V122]
- `main` ends with `COMPILED` when `read_input()` matches `Ok(text)`, when `parse(&text)` matches `Some(expr)`, on arm `Ok(())` of `match write_all(OUTPUT, &compile(expr))`. [X245]
- `main` ends with `IO_FAILED` when `read_input()` matches `Ok(text)`, when `parse(&text)` matches `Some(expr)`, on arm `Err(_)` of `match write_all(OUTPUT, &compile(expr))`. [X246]
- The body of `main` has no other end: 4 in all, each listed above; a call in it may still panic or never return. [X247, X243, X244, X245, X246]
- `main` may panic, may not end, its IO is unconfined; status `verdict` (crate). [M3, R314, R315, R316, S32]
- `read_input` is called by `main` once, unguarded. [X237]
- `read_input` calls the library's `Vec::new()` once, unguarded, and binds its result to `mut text`. [X248]
- `buffer` starts as `[0; 4096]` (an array of 4096 copies of `0`); it is used in the argument `&mut buffer` of `io::read`, and in the argument `&buffer[..count]` of `extend_from_slice`. [V128]
- `read_input` repeats `loop`, which has no condition; it leaves the loop only by `return Ok(text)` and 1 `?`. [X251]
- `read_input` calls the library's `io::read(INPUT, &mut buffer)` in each iteration of `loop`; `?` ends `read_input` with its error (`INPUT` is `0` (`examples/exprc/cli/src/main.rt:12`)). [X249, V126]
- The contract of the library's `io::read` says, after each system call: `specs.io.Own (specs.io.Reads file (length buffer.old) io.old) io.log`, with `file` = `INPUT` = `0` (`STANDARD_INPUT` in the callee's file). [X255, C54, V130]
- `count` is the result of `io::read(INPUT, &mut buffer)?`, known only at run time; it is used in the condition `count == 0`, and in the argument `&buffer[..count]` of `extend_from_slice`. [V129]
- `read_input` ends with `Ok(text)` if the `?` exit above did not happen, and in each iteration of `loop`, when `count == 0`. [X253, X252]
- `read_input` calls the library's `text.extend_from_slice(&buffer[..count])` in each iteration of `loop`, when `count == 0` is false, and does not use its result. [X250]
- The body of `read_input` has no other end: 2 in all, each listed above; a call in it may still panic or never return. [X254, X252, X253]
- `read_input` may panic, may not end, its IO is unconfined; status `verdict` (crate). [M4, R321, R322, R323, S33]
- `parse::parse` is made of `parse::is_space`, `parse::read_word`, `expr::free`. [X265, X268, X270, X274]
- `parse::parse` is called by `main` when `read_input()` matches `Ok(text)`. [X238]
- `parse::parse` calls the library's `Vec::new()` once, unguarded, and binds its result to `mut stack`. [X263]
- `stack` is the result of `Vec::new()`, known only at run time; it is used in `fine && read_word(&mut stack, &word)`, in the condition `fine && stack.len() == 1`, in `stack.pop()`, in the argument `stack` of `free`. [V136]
- `parse::parse` calls the library's `Vec::new()` once, unguarded, and binds its result to `mut word`. [X264]
- `word` is the result of `Vec::new()`, known only at run time; it is used in `word.push(*byte)`, in the condition `word.len() > 0 && (is_space(*byte) || rest.len() == 0)`, in `fine && read_word(&mut stack, &word)`. [V137]
- `fine` starts as `true`; it is used in `fine && read_word(&mut stack, &word)`, and in the condition `fine && stack.len() == 1`. [V138]
- `parse::parse` repeats `while let [byte, rest @ ..] = text`; it leaves the loop when `text` does not match `[byte, rest @ ..]`. [X275]
- `byte` is bound to `text` through the pattern `[byte, rest @ ..]`; it is used in the condition `!is_space(*byte)`, in the argument `*byte` of `push`, in the condition `word.len() > 0 && (is_space(*byte) || rest.len() == 0)`. [V139]
- `rest` is bound to `text` through the pattern `[byte, rest @ ..]`; it is used in the condition `word.len() > 0 && (is_space(*byte) || rest.len() == 0)`, and in `rest`, which is assigned to `text`. [V140]
- `parse::parse` calls `is_space(*byte)` in each iteration of `while let [byte, rest @ ..] = text`, in the condition `!is_space(*byte)`. [X265]
- `parse::parse` calls the library's `word.push(*byte)` in each iteration of `while let [byte, rest @ ..] = text`, when `!is_space(*byte)`, and does not use its result. [X266]
- `parse::parse` calls `is_space(*byte)` in each iteration of `while let [byte, rest @ ..] = text`, when `word.len() > 0`, in the condition `word.len() > 0 && (is_space(*byte) || rest.len() == 0)`. [X268]
- `parse::parse` calls `read_word(&mut stack, &word)` in each iteration of `while let [byte, rest @ ..] = text`, when `word.len() > 0 && (is_space(*byte) || rest.len() == 0)`, when `fine`, as an operand of `fine && read_word(&mut stack, &word)`. (This step comes after an ambiguous call, which may lead somewhere this story doesn't show.) [X270, X269]
- `text` is set to `rest`, which reads `rest`; `text` is in the condition of `while let [byte, rest @ ..] = text`. [V143]
- `parse::parse` calls the library's `stack.pop()` after the loop `while let [byte, rest @ ..] = text` ends, when `fine && stack.len() == 1`, and binds its result to `whole`. (This step comes after an ambiguous call, which may lead somewhere this story doesn't show.) [X273, X269]
- `parse::parse` calls `free(stack)` after the loop `while let [byte, rest @ ..] = text` ends, and does not use its result. (This step comes after an ambiguous call, which may lead somewhere this story doesn't show.) [X274, X269]
- `parse::parse` ends with `whole` after the loop `while let [byte, rest @ ..] = text` ends. [X276]
- The body of `parse::parse` has no other end: 1 in all, each listed above; a call in it may still panic or never return. [X277, X276]
- `parse::parse` guarantees: `parse::parse` has no clause and no mark of its own: Rattle's default promise (no undefined behavior, no IO of its own) and its crate's marks apply. [M6]
- `parse::parse` may panic, may not end, its IO is confined; status `verdict` (crate). [R342, R343, R344, S35]
- `parse::is_space` is called by `parse::parse` at 2 call sites: in each iteration of `while let [byte, rest @ ..] = text`; in each iteration of `while let [byte, rest @ ..] = text`, when `word.len() > 0`. [X265, X268]
- `parse::is_space` calls the macro `matches!(byte, b' ' | b'\t' | b'\n' | b'\r')` once, unguarded, and returns its result. [X318]
- `parse::is_space` ends with `matches!(byte, b' ' | b'\t' | b'\n' | b'\r')` always. [X319]
- The body of `parse::is_space` has no other end: 1 in all, each listed above; a call in it may still panic or never return. [X320, X319]
- `parse::is_space` guarantees: `parse::is_space` has no clause and no mark of its own: Rattle's default promise (no undefined behavior, no IO of its own) and its crate's marks apply. [M12]
- `parse::is_space` may panic, may not end, its IO is confined; status `verdict` (crate). [R393, R394, R395, S41]
- `parse::read_word` is made of `parse::unary_op`, `parse::pop`, `parse::binary_op`, `parse::number`. [X278, X280, X284, X285, X282, X287]
- `parse::read_word` is called by `parse::parse` in each iteration of `while let [byte, rest @ ..] = text`, when `word.len() > 0 && (is_space(*byte) || rest.len() == 0)`, when `fine`. [X270]
- Of `parse::read_word`, its author says: "Returns false if the word is unknown or lacks operands." (author's words) [A22]
- `parse::read_word` calls `unary_op(word)` once, unguarded, in the condition `let Some(op) = unary_op(word)`. [X278]
- `parse::read_word` ends with `false` when `let Some(op) = unary_op(word)`, when `stack.len() < 1`. [X289]
- `parse::read_word` calls `pop(stack)` when `let Some(op) = unary_op(word)`, when `stack.len() < 1` is false, and binds its result to `operand`. [X280]
- `parse::read_word` calls the library's `stack.push(Expr::Un(op, operand))` when `let Some(op) = unary_op(word)`, when `stack.len() < 1` is false, and does not use its result. [X281]
- `parse::read_word` calls `binary_op(word)` when `let Some(op) = unary_op(word)` is false, in the condition `let Some(op) = binary_op(word)`. [X282]
- `parse::read_word` ends with `false` when `let Some(op) = unary_op(word)` is false, when `let Some(op) = binary_op(word)`, when `stack.len() < 2`. [X290]
- `parse::read_word` calls `pop(stack)` when `let Some(op) = unary_op(word)` is false, when `let Some(op) = binary_op(word)`, when `stack.len() < 2` is false, and binds its result to `right`. [X284]
- `parse::read_word` calls `pop(stack)` when `let Some(op) = unary_op(word)` is false, when `let Some(op) = binary_op(word)`, when `stack.len() < 2` is false, and binds its result to `left`. [X285]
- `parse::read_word` calls the library's `stack.push(Expr::Bin(op, left, right))` when `let Some(op) = unary_op(word)` is false, when `let Some(op) = binary_op(word)`, when `stack.len() < 2` is false, and does not use its result. [X286]
- `parse::read_word` calls `number(word)` when `let Some(op) = unary_op(word)` is false, when `let Some(op) = binary_op(word)` is false, in the condition `let Some(n) = number(word)`. [X287]
- `parse::read_word` calls the library's `stack.push(Expr::Const(n))` when `let Some(op) = unary_op(word)` is false, when `let Some(op) = binary_op(word)` is false, when `let Some(n) = number(word)`, and does not use its result. [X288]
- `parse::read_word` ends with `false` when `let Some(op) = unary_op(word)` is false, when `let Some(op) = binary_op(word)` is false, when `let Some(n) = number(word)` is false. [X291]
- `parse::read_word` ends with `true` if none of the returns above happened. [X292, X289, X290, X291]
- The body of `parse::read_word` has no other end: 4 in all, each listed above; a call in it may still panic or never return. [X293, X289, X290, X291, X292]
- `parse::read_word` guarantees: `parse::read_word` has no clause and no mark of its own: Rattle's default promise (no undefined behavior, no IO of its own) and its crate's marks apply. [M7]
- `parse::read_word` may panic, may not end, its IO is confined; status `verdict` (crate). [R362, R363, R364, S36]
- `parse::unary_op` is called by `parse::read_word` once, unguarded. [X278]
- `parse::unary_op` ends with `Some(UnOp::Neg)` on arm `b"neg"` of `match word`. [X299]
- `parse::unary_op` ends with `Some(UnOp::Not)` on arm `b"not"` of `match word`. [X300]
- `parse::unary_op` ends with `None` on arm `_` of `match word`. [X301]
- The body of `parse::unary_op` has no other end: 3 in all, each listed above. [X302, X299, X300, X301]
- `parse::unary_op` guarantees: `parse::unary_op` has no clause and no mark of its own: Rattle's default promise (no undefined behavior, no IO of its own) and its crate's marks apply. [M9]
- `parse::unary_op` may panic, may not end, its IO is confined; status `verdict` (crate). [R373, R374, R375, S38]
- `parse::pop` is called by `parse::read_word` at 3 call sites: when `let Some(op) = unary_op(word)`, when `stack.len() < 1` is false; when `let Some(op) = unary_op(word)` is false, when `let Some(op) = binary_op(word)`, when `stack.len() < 2` is false. [X280, X284, X285]
- `parse::pop` calls the library's `Box::new(stack.pop().unwrap())` once, unguarded, and returns its result. [X296]
- `parse::pop` ends with `Box::new(stack.pop().unwrap())` always. [X297]
- The body of `parse::pop` has no other end: 1 in all, each listed above; a call in it may still panic or never return. [X298, X297]
- `parse::pop` guarantees: `parse::pop` has no clause and no mark of its own: Rattle's default promise (no undefined behavior, no IO of its own) and its crate's marks apply. [M8]
- `parse::pop` may panic, may not end, its IO is confined; status `verdict` (crate). [R368, R369, R370, S37]
- `parse::binary_op` is called by `parse::read_word` when `let Some(op) = unary_op(word)` is false. [X282]
- `parse::binary_op` ends with `Some(BinOp::Add)` on arm `b"add"` of `match word`. [X303]
- `parse::binary_op` ends with `Some(BinOp::Sub)` on arm `b"sub"` of `match word`. [X304]
- `parse::binary_op` ends with `Some(BinOp::Mul)` on arm `b"mul"` of `match word`. [X305]
- `parse::binary_op` ends with `Some(BinOp::And)` on arm `b"and"` of `match word`. [X306]
- `parse::binary_op` ends with `Some(BinOp::Or)` on arm `b"or"` of `match word`. [X307]
- `parse::binary_op` ends with `Some(BinOp::Xor)` on arm `b"xor"` of `match word`. [X308]
- `parse::binary_op` ends with `None` on arm `_` of `match word`. [X309]
- The body of `parse::binary_op` has no other end: 7 in all, each listed above. [X310, X303, X304, X305, X306, X307, X308, X309]
- `parse::binary_op` guarantees: `parse::binary_op` has no clause and no mark of its own: Rattle's default promise (no undefined behavior, no IO of its own) and its crate's marks apply. [M10]
- `parse::binary_op` may panic, may not end, its IO is confined; status `verdict` (crate). [R382, R383, R384, S39]
- `parse::number` is called by `parse::read_word` when `let Some(op) = unary_op(word)` is false, when `let Some(op) = binary_op(word)` is false. [X287]
- `parse::number` calls `str::from_utf8(word).ok()?.parse::<i64>().ok()` (ambiguous: 1 candidate) once, unguarded, and returns its result. (This step comes after an ambiguous call, which may lead somewhere this story doesn't show.) [X314, X312]
- `parse::number` ends with `str::from_utf8(word).ok()?.parse::<i64>().ok()` if the `?` exit above did not happen. [X316, X315]
- The body of `parse::number` has no other end: 2 in all, each listed above; a call in it may still panic or never return. [X317, X315, X316]
- `parse::number` guarantees: `parse::number` has no clause and no mark of its own: Rattle's default promise (no undefined behavior, no IO of its own) and its crate's marks apply. [M11]
- `parse::number` may panic, may not end, its IO is confined; status `verdict` (crate). [R389, R390, R391, S40]
- `write_all` is called by `main` at 3 call sites: when `read_input()` matches `Ok(text)`, when `parse(&text)` does not match `Some(expr)`; when `read_input()` matches `Ok(text)`, when `parse(&text)` matches `Some(expr)`. [X239, X240, X242]
- Of `write_all`, its author says: "A write may take only some of the bytes." (author's words) [A21]
- `write_all` repeats `while bytes.len() > 0`; it leaves the loop when `bytes.len() > 0` is false, or by 1 `?`. [X258]
- `write_all` calls the library's `io::write(file, bytes)` in each iteration of `while bytes.len() > 0`; `?` ends `write_all` with its error. [X257]
- The contract of the library's `io::write` says, after each system call: `specs.io.Own (specs.io.Writes file bytes.now io.old) io.log`, with `file` = `file`. [X262, C55]
- `written` is the result of `io::write(file, bytes)?`, known only at run time; it is used in `&bytes[written..]`, which is assigned to `bytes`. [V133]
- `bytes` is set to `&bytes[written..]`, which reads `bytes` and `written`; `bytes` is in the condition of `while bytes.len() > 0`. [V134]
- `write_all` ends with `Ok(())` if the `?` exit above did not happen, and after the loop `while bytes.len() > 0` ends. [X260, X259]
- The body of `write_all` has no other end: 2 in all, each listed above; a call in it may still panic or never return. [X261, X259, X260]
- `write_all` may panic, may not end, its IO is unconfined; status `verdict` (crate). [M5, R327, R328, R329, S34]
- From `main` the process goes on in crate `exprc`, at `expr::free`, `compile`; that crate's part tells the inside. [X274, X241]

</details>

<details>
<summary><code>exprc</code>: 10 processes (<code>assembler::assemble</code>, <code>assembler::encode</code>, <code>assembler::little_endian</code>, <code>compile</code>, 6 more), 31 functions</summary>

#### Process `assembler::assemble`

- `assembler::assemble` promises: when it returns: `model.EncodesAll result instrs.now` (original). [C1, D1]
- `assembler::assemble` is made of `assembler::encode`. [X2]
- `assembler::assemble` calls the library's `Vec::new()` once, unguarded, and binds its result to `mut code`. [X1]
- `code` is the result of `Vec::new()`, known only at run time; it is used in the argument `&mut code` of `encode`, and in the returned value `code`. [V2]
- `assembler::assemble` repeats `while let [first, rest @ ..] = instrs`; it leaves the loop when `instrs` does not match `[first, rest @ ..]`. [X3]
- `rest` is bound to `instrs` through the pattern `[first, rest @ ..]`; it is used in `rest`, which is assigned to `instrs`. [V4]
- `assembler::assemble` calls `encode(&mut code, *first)` in each iteration of `while let [first, rest @ ..] = instrs`, and does not use its result. [X2]
- `instrs` is set to `rest`, which reads `rest`; `instrs` is in the condition of `while let [first, rest @ ..] = instrs`. [V5]
- `assembler::assemble` ends with `code` after the loop `while let [first, rest @ ..] = instrs` ends. [X4]
- The body of `assembler::assemble` has no other end: 1 in all, each listed above; a call in it may still panic or never return. [X5, X4]
- `assembler::assemble` guarantees: when it returns: `model.EncodesAll result instrs.now` (original). [C1, D1]
- `assembler::assemble` never panics, ends, its IO is confined; status `verdict` (crate). [M1, R3, R4, R5, S1]
- `assembler::encode` is made of `assembler::number`, `assembler::mod_rm`, `assembler::encode_mov_imm`, `assembler::encode_alu`, `assembler::encode_jump`. [X6, X7, X11, X14, X18, X19, X22, X25, X26, X29, X31, X8, X12, X15, X20, X23, X27, X10, X17, X33]
- `assembler::encode` is called by `assembler::assemble` in each iteration of `while let [first, rest @ ..] = instrs`. [X2]
- `assembler::encode` calls `number(src)` on arm `Instr::Mov(dst, src)` of `match instr`, in the argument `&[ REX_W, 0x89, mod_rm(number(src), number(dst)), ]` of `extend_from_slice`. [X6]
- `assembler::encode` calls `number(dst)` on arm `Instr::Mov(dst, src)` of `match instr`, in the argument `&[ REX_W, 0x89, mod_rm(number(src), number(dst)), ]` of `extend_from_slice`. [X7]
- `assembler::encode` calls `mod_rm(number(src), number(dst))` on arm `Instr::Mov(dst, src)` of `match instr`, in the argument `&[ REX_W, 0x89, mod_rm(number(src), number(dst)), ]` of `extend_from_slice`. [X8]
- `assembler::encode` calls the library's `code.extend_from_slice(&[ REX_W, 0x89, mod_rm(number(src), number(dst)), ])` on arm `Instr::Mov(dst, src)` of `match instr`, and returns its result (`REX_W` is `0x48` (`examples/exprc/src/assembler.rt:98`)). [X9, V6]
- `assembler::encode` ends with `code.extend_from_slice(&[ REX_W, 0x89, mod_rm(number(src), number(dst)), ])` on arm `Instr::Mov(dst, src)` of `match instr`. [X35]
- `assembler::encode` calls `encode_mov_imm(code, dst, bits)` on arm `Instr::MovImm(dst, bits)` of `match instr`, and returns its result. [X10]
- `assembler::encode` ends with `encode_mov_imm(code, dst, bits)` on arm `Instr::MovImm(dst, bits)` of `match instr`. [X36]
- `assembler::encode` calls `number(r)` on arm `Instr::Neg(r)` of `match instr`, in the argument `&[REX_W, 0xF7, mod_rm(3, number(r))]` of `extend_from_slice`. [X11]
- `assembler::encode` calls `mod_rm(3, number(r))` on arm `Instr::Neg(r)` of `match instr`, in the argument `&[REX_W, 0xF7, mod_rm(3, number(r))]` of `extend_from_slice`. [X12]
- `assembler::encode` calls the library's `code.extend_from_slice(&[REX_W, 0xF7, mod_rm(3, number(r))])` on arm `Instr::Neg(r)` of `match instr`, and returns its result. [X13]
- `assembler::encode` ends with `code.extend_from_slice(&[REX_W, 0xF7, mod_rm(3, number(r))])` on arm `Instr::Neg(r)` of `match instr`. [X37]
- `assembler::encode` calls `number(r)` on arm `Instr::Not(r)` of `match instr`, in the argument `&[REX_W, 0xF7, mod_rm(2, number(r))]` of `extend_from_slice`. [X14]
- `assembler::encode` calls `mod_rm(2, number(r))` on arm `Instr::Not(r)` of `match instr`, in the argument `&[REX_W, 0xF7, mod_rm(2, number(r))]` of `extend_from_slice`. [X15]
- `assembler::encode` calls the library's `code.extend_from_slice(&[REX_W, 0xF7, mod_rm(2, number(r))])` on arm `Instr::Not(r)` of `match instr`, and returns its result. [X16]
- `assembler::encode` ends with `code.extend_from_slice(&[REX_W, 0xF7, mod_rm(2, number(r))])` on arm `Instr::Not(r)` of `match instr`. [X38]
- `assembler::encode` calls `encode_alu(code, op, dst, src)` on arm `Instr::Alu(op, dst, src)` of `match instr`, and returns its result. [X17]
- `assembler::encode` ends with `encode_alu(code, op, dst, src)` on arm `Instr::Alu(op, dst, src)` of `match instr`. [X39]
- `assembler::encode` calls `number(dst)` on arm `Instr::Imul(dst, src)` of `match instr`, in the argument `&[ REX_W, 0x0F, 0xAF, mod_rm(number(dst), number(src)), ]` of `extend_from_slice`. [X18]
- `assembler::encode` calls `number(src)` on arm `Instr::Imul(dst, src)` of `match instr`, in the argument `&[ REX_W, 0x0F, 0xAF, mod_rm(number(dst), number(src)), ]` of `extend_from_slice`. [X19]
- `assembler::encode` calls `mod_rm(number(dst), number(src))` on arm `Instr::Imul(dst, src)` of `match instr`, in the argument `&[ REX_W, 0x0F, 0xAF, mod_rm(number(dst), number(src)), ]` of `extend_from_slice`. [X20]
- `assembler::encode` calls the library's `code.extend_from_slice(&[ REX_W, 0x0F, 0xAF, mod_rm(number(dst), number(src)), ])` on arm `Instr::Imul(dst, src)` of `match instr`, and returns its result. [X21]
- `assembler::encode` ends with `code.extend_from_slice(&[ REX_W, 0x0F, 0xAF, mod_rm(number(dst), number(src)), ])` on arm `Instr::Imul(dst, src)` of `match instr`. [X40]
- `assembler::encode` calls `number(r)` on arm `Instr::Div(r)` of `match instr`, in the argument `&[REX_W, 0xF7, mod_rm(6, number(r))]` of `extend_from_slice`. [X22]
- `assembler::encode` calls `mod_rm(6, number(r))` on arm `Instr::Div(r)` of `match instr`, in the argument `&[REX_W, 0xF7, mod_rm(6, number(r))]` of `extend_from_slice`. [X23]
- `assembler::encode` calls the library's `code.extend_from_slice(&[REX_W, 0xF7, mod_rm(6, number(r))])` on arm `Instr::Div(r)` of `match instr`, and returns its result. [X24]
- `assembler::encode` ends with `code.extend_from_slice(&[REX_W, 0xF7, mod_rm(6, number(r))])` on arm `Instr::Div(r)` of `match instr`. [X41]
- `assembler::encode` calls `number(r)` on arm `Instr::Test(r)` of `match instr`, in the argument `&[REX_W, 0x85, mod_rm(number(r), number(r))]` of `extend_from_slice`. [X25]
- `assembler::encode` calls `number(r)` on arm `Instr::Test(r)` of `match instr`, in the argument `&[REX_W, 0x85, mod_rm(number(r), number(r))]` of `extend_from_slice`. [X26]
- `assembler::encode` calls `mod_rm(number(r), number(r))` on arm `Instr::Test(r)` of `match instr`, in the argument `&[REX_W, 0x85, mod_rm(number(r), number(r))]` of `extend_from_slice`. [X27]
- `assembler::encode` calls the library's `code.extend_from_slice(&[REX_W, 0x85, mod_rm(number(r), number(r))])` on arm `Instr::Test(r)` of `match instr`, and returns its result. [X28]
- `assembler::encode` ends with `code.extend_from_slice(&[REX_W, 0x85, mod_rm(number(r), number(r))])` on arm `Instr::Test(r)` of `match instr`. [X42]
- `assembler::encode` calls `number(r)` on arm `Instr::Push(r)` of `match instr`, in the argument `0x50 + number(r)` of `push`. [X29]
- `assembler::encode` calls the library's `code.push(0x50 + number(r))` on arm `Instr::Push(r)` of `match instr`, and returns its result. [X30]
- `assembler::encode` ends with `code.push(0x50 + number(r))` on arm `Instr::Push(r)` of `match instr`. [X43]
- `assembler::encode` calls `number(r)` on arm `Instr::Pop(r)` of `match instr`, in the argument `0x58 + number(r)` of `push`. [X31]
- `assembler::encode` calls the library's `code.push(0x58 + number(r))` on arm `Instr::Pop(r)` of `match instr`, and returns its result. [X32]
- `assembler::encode` ends with `code.push(0x58 + number(r))` on arm `Instr::Pop(r)` of `match instr`. [X44]
- `assembler::encode` calls `encode_jump(code, cond, offset)` on arm `Instr::JumpIf(cond, offset)` of `match instr`, and returns its result. [X33]
- `assembler::encode` ends with `encode_jump(code, cond, offset)` on arm `Instr::JumpIf(cond, offset)` of `match instr`. [X45]
- `assembler::encode` calls the library's `code.extend_from_slice(&[0x0F, 0x05])` on arm `Instr::Syscall` of `match instr`, and returns its result. [X34]
- `assembler::encode` ends with `code.extend_from_slice(&[0x0F, 0x05])` on arm `Instr::Syscall` of `match instr`. [X46]
- The body of `assembler::encode` has no other end: 12 in all, each listed above; a call in it may still panic or never return. [X47, X35, X36, X37, X38, X39, X40, X41, X42, X43, X44, X45, X46]
- `assembler::encode` guarantees: when it returns: for some `bytes` of `List ℕ`, `code.new` is `code.old ++ bytes`, and `model.Encodes bytes instr` holds. [C2, D2]
- `assembler::encode` never panics, ends, its IO is confined; status `verdict` (crate). [M1, R46, R47, R48, S2]
- `assembler::number` is called by `assembler::encode` at 11 call sites: on arm `Instr::Mov(dst, src)` of `match instr`; on arm `Instr::Neg(r)` of `match instr`; on arm `Instr::Not(r)` of `match instr`; on arm `Instr::Imul(dst, src)` of `match instr`; on arm `Instr::Div(r)` of `match instr`; on arm `Instr::Test(r)` of `match instr`; on arm `Instr::Push(r)` of `match instr`; on arm `Instr::Pop(r)` of `match instr`. [X6, X7, X11, X14, X18, X19, X22, X25, X26, X29, X31]
- `assembler::number` is called by `assembler::encode_mov_imm` at 2 call sites: when `bits < 0x8000_0000 || 0xFFFF_FFFF_8000_0000 <= bits`; when `bits < 0x8000_0000 || 0xFFFF_FFFF_8000_0000 <= bits` is false. [X48, X52]
- `assembler::number` is called by `assembler::encode_alu` at 2 call sites, each unguarded. [X58, X59]
- `assembler::number` ends with `r as u8` always. [X72]
- The body of `assembler::number` has no other end: 1 in all, each listed above. [X73, X72]
- `assembler::number` guarantees: when it returns: the result is `model.Gpr-number r`, and `result` is less than `8`. [C8, D6]
- `assembler::number` never panics, ends, its IO is confined; status `verdict` (crate). [M1, R76, R77, R78, S7]
- `assembler::mod_rm` is called by `assembler::encode` at 6 call sites: on arm `Instr::Mov(dst, src)` of `match instr`; on arm `Instr::Neg(r)` of `match instr`; on arm `Instr::Not(r)` of `match instr`; on arm `Instr::Imul(dst, src)` of `match instr`; on arm `Instr::Div(r)` of `match instr`; on arm `Instr::Test(r)` of `match instr`. [X8, X12, X15, X20, X23, X27]
- `assembler::mod_rm` is called by `assembler::encode_mov_imm` when `bits < 0x8000_0000 || 0xFFFF_FFFF_8000_0000 <= bits`. [X49]
- `assembler::mod_rm` is called by `assembler::encode_alu` once, unguarded. [X60]
- Of `assembler::mod_rm`, its author says: "The byte that names a register, and either another register or more of the opcode." (author's words) [A11]
- `assembler::mod_rm` ends with `0xC0 + 8 * reg + rm` always. [X70]
- The body of `assembler::mod_rm` has no other end: 1 in all, each listed above. [X71, X70]
- `assembler::mod_rm` needs: it needs: `reg` is less than `8`, and `rm` is less than `8`. [C6]
- `assembler::mod_rm` guarantees: when it returns: the result is `0xC0 + 8 * reg + rm`. [C7]
- `assembler::mod_rm` never panics, ends, its IO is confined; status `verdict` (crate). [M1, R73, R74, R75, S6]
- `assembler::encode_mov_imm` is made of `assembler::number`, `assembler::mod_rm`, `assembler::little_endian`. [X48, X52, X49, X51, X54]
- `assembler::encode_mov_imm` is called by `assembler::encode` on arm `Instr::MovImm(dst, bits)` of `match instr`. [X10]
- Of `assembler::encode_mov_imm`, its author says: "Uses the four-byte form if the number fits in an `i32`." (author's words) [A10]
- `assembler::encode_mov_imm` calls `number(dst)` when `bits < 0x8000_0000 || 0xFFFF_FFFF_8000_0000 <= bits`, in the argument `&[REX_W, 0xC7, mod_rm(0, number(dst))]` of `extend_from_slice`. [X48]
- `assembler::encode_mov_imm` calls `mod_rm(0, number(dst))` when `bits < 0x8000_0000 || 0xFFFF_FFFF_8000_0000 <= bits`, in the argument `&[REX_W, 0xC7, mod_rm(0, number(dst))]` of `extend_from_slice`. [X49]
- `assembler::encode_mov_imm` calls the library's `code.extend_from_slice(&[REX_W, 0xC7, mod_rm(0, number(dst))])` when `bits < 0x8000_0000 || 0xFFFF_FFFF_8000_0000 <= bits`, and does not use its result (`REX_W` is `0x48` (`examples/exprc/src/assembler.rt:98`)). [X50, V6]
- `assembler::encode_mov_imm` calls `little_endian(code, 4, bits)` when `bits < 0x8000_0000 || 0xFFFF_FFFF_8000_0000 <= bits`, and does not use its result. [X51]
- `assembler::encode_mov_imm` ends with `()` when `bits < 0x8000_0000 || 0xFFFF_FFFF_8000_0000 <= bits`. [X55]
- `assembler::encode_mov_imm` calls `number(dst)` when `bits < 0x8000_0000 || 0xFFFF_FFFF_8000_0000 <= bits` is false, in the argument `&[REX_W, 0xB8 + number(dst)]` of `extend_from_slice`. [X52]
- `assembler::encode_mov_imm` calls the library's `code.extend_from_slice(&[REX_W, 0xB8 + number(dst)])` when `bits < 0x8000_0000 || 0xFFFF_FFFF_8000_0000 <= bits` is false, and does not use its result. [X53]
- `assembler::encode_mov_imm` calls `little_endian(code, 8, bits)` when `bits < 0x8000_0000 || 0xFFFF_FFFF_8000_0000 <= bits` is false, and does not use its result. [X54]
- `assembler::encode_mov_imm` ends with `()` when `bits < 0x8000_0000 || 0xFFFF_FFFF_8000_0000 <= bits` is false. [X56]
- The body of `assembler::encode_mov_imm` has no other end: 2 in all, each listed above; a call in it may still panic or never return. [X57, X55, X56]
- `assembler::encode_mov_imm` guarantees: when it returns: for some `bytes` of `List ℕ`, `code.new` is `code.old ++ bytes`, and `model.Encodes bytes (model.mov_imm dst bits)` holds. [C3, D2, D3]
- `assembler::encode_mov_imm` never panics, ends, its IO is confined; status `verdict` (crate). [M1, R56, R57, R58, S3]
- `assembler::little_endian` is called by `assembler::encode_mov_imm` at 2 call sites: when `bits < 0x8000_0000 || 0xFFFF_FFFF_8000_0000 <= bits`; when `bits < 0x8000_0000 || 0xFFFF_FFFF_8000_0000 <= bits` is false. [X51, X54]
- `assembler::little_endian` is called by `assembler::encode_jump` once, unguarded. [X67]
- `assembler::little_endian` repeats `while width > 0`; it leaves the loop when `width > 0` is false. [X75]
- `assembler::little_endian` calls the library's `out.push((value % 256) as u8)` in each iteration of `while width > 0`, and does not use its result. [X74]
- `width` is set to `width - 1`; `width` is in the condition of `while width > 0`. [V44]
- `assembler::little_endian` ends with `()` after the loop `while width > 0` ends. [X76]
- The body of `assembler::little_endian` has no other end: 1 in all, each listed above; a call in it may still panic or never return. [X77, X76]
- `assembler::little_endian` guarantees: when it returns: for some `bytes` of `List ℕ`, `out.new` is `out.old ++ bytes`, and `as_bytes bytes` is `model.bytes_of width value`. [C9, D7, D8]
- `assembler::little_endian` never panics, ends, its IO is confined; status `verdict` (crate). [M1, R80, R81, R82, S8]
- `assembler::encode_alu` is made of `assembler::number`, `assembler::mod_rm`. [X58, X59, X60]
- `assembler::encode_alu` is called by `assembler::encode` on arm `Instr::Alu(op, dst, src)` of `match instr`. [X17]
- `assembler::encode_alu` calls `number(src)` once, unguarded, in the argument `&[REX_W, opcode, mod_rm(number(src), number(dst))]` of `extend_from_slice`. [X58]
- `assembler::encode_alu` calls `number(dst)` once, unguarded, in the argument `&[REX_W, opcode, mod_rm(number(src), number(dst))]` of `extend_from_slice`. [X59]
- `assembler::encode_alu` calls `mod_rm(number(src), number(dst))` once, unguarded, in the argument `&[REX_W, opcode, mod_rm(number(src), number(dst))]` of `extend_from_slice`. [X60]
- `assembler::encode_alu` calls the library's `code.extend_from_slice(&[REX_W, opcode, mod_rm(number(src), number(dst))])` once, unguarded, and does not use its result (`REX_W` is `0x48` (`examples/exprc/src/assembler.rt:98`)). [X61, V6]
- `assembler::encode_alu` ends with `()` always. [X62]
- The body of `assembler::encode_alu` has no other end: 1 in all, each listed above; a call in it may still panic or never return. [X63, X62]
- `assembler::encode_alu` guarantees: when it returns: for some `bytes` of `List ℕ`, `code.new` is `code.old ++ bytes`, and `model.Encodes bytes (model.alu op dst src)` holds. [C4, D2, D4]
- `assembler::encode_alu` never panics, ends, its IO is confined; status `verdict` (crate). [M1, R63, R64, R65, S4]
- `assembler::encode_jump` is made of `assembler::little_endian`. [X67]
- `assembler::encode_jump` is called by `assembler::encode` on arm `Instr::JumpIf(cond, offset)` of `match instr`. [X33]
- `assembler::encode_jump` calls `little_endian(code, 1, (offset as i64).cast_unsigned())` once, unguarded, and does not use its result. [X67]
- `assembler::encode_jump` ends with `()` always. [X68]
- The body of `assembler::encode_jump` has no other end: 1 in all, each listed above; a call in it may still panic or never return. [X69, X68]
- `assembler::encode_jump` guarantees: when it returns: for some `bytes` of `List ℕ`, `code.new` is `code.old ++ bytes`, and `model.Encodes bytes (model.jump_if cond offset)` holds. [C5, D2, D5]
- `assembler::encode_jump` never panics, ends, its IO is confined; status `verdict` (crate). [M1, R70, R71, R72, S5]

#### Process `assembler::encode`

- `assembler::encode` promises: when it returns: for some `bytes` of `List ℕ`, `code.new` is `code.old ++ bytes`, and `model.Encodes bytes instr` holds. [C2, D2]

#### Process `assembler::little_endian`

- `assembler::little_endian` promises: when it returns: for some `bytes` of `List ℕ`, `out.new` is `out.old ++ bytes`, and `as_bytes bytes` is `model.bytes_of width value`. [C9, D7, D8]

#### Process `compile`

- `compile` promises: when it returns: for every `host` of `Host`, every `launch` of `Launch`, if `Ready host launch` holds, then `Correct x86Isa host Allocator.any Scope-alone writes_succeed (file result) launch λ _ trace status. Wrote (twin.interpret expr) trace × (status ≡ exited 0)` holds (`Prints` unfolded once). [C24, D24, D23]
- `compile` is made of `evaluate::evaluate`, `link::link`. [X174, X175]
- `compile` calls `evaluate(expr)` once, unguarded, in the argument `&evaluate(expr)` of `link`. [X174]
- `compile` calls `link(&evaluate(expr))` once, unguarded, and returns its result. [X175]
- `compile` ends with `link(&evaluate(expr))` always. [X176]
- The body of `compile` has no other end: 1 in all, each listed above; a call in it may still panic or never return. [X177, X176]
- `compile` guarantees: when it returns: for every `host` of `Host`, every `launch` of `Launch`, if `Ready host launch` holds, then `Correct x86Isa host Allocator.any Scope-alone writes_succeed (file result) launch λ _ trace status. Wrote (twin.interpret expr) trace × (status ≡ exited 0)` holds (`Prints` unfolded once). [C24, D24, D23]
- `compile` never panics, ends, its IO is confined; status `verdict` (crate). [M1, R207, R208, R209, S21]
- `evaluate::evaluate` is made of `evaluate::visit`, `assembler::encode`. [X105, X106]
- `evaluate::evaluate` is called by `compile` once, unguarded. [X174]
- `evaluate::evaluate` calls the library's `Vec::new()` once, unguarded, and binds its result to `mut code`. [X102]
- `code` is the result of `Vec::new()`, known only at run time; it is used in the argument `&mut code` of `encode`, and in the returned value `code`. [V70]
- `evaluate::evaluate` calls the macro `vec![Task::Visit(expr)]` once, unguarded, and binds its result to `mut tasks`. [X103]
- `tasks` is the result of `vec![Task::Visit(expr)]`, known only at run time; it is used in the condition `let Some(task) = tasks.pop()`, in the argument `&mut tasks` of `visit`, in `tasks.destroy_empty()`. [V71]
- `evaluate::evaluate` repeats `while let Some(task) = tasks.pop()`; it leaves the loop when `tasks.pop()` does not match `Some(task)`. [X108]
- `evaluate::evaluate` calls `visit(&mut tasks, part)` in each iteration of `while let Some(task) = tasks.pop()`, on arm `Task::Visit(part)` of `match task`. [X105]
- `evaluate::evaluate` calls `encode(&mut code, instr)` in each iteration of `while let Some(task) = tasks.pop()`, on arm `Task::Emit(instr)` of `match task`. [X106]
- `evaluate::evaluate` calls the library's `tasks.destroy_empty()` after the loop `while let Some(task) = tasks.pop()` ends, and does not use its result. [X107]
- `evaluate::evaluate` ends with `code` after the loop `while let Some(task) = tasks.pop()` ends. [X109]
- The body of `evaluate::evaluate` has no other end: 1 in all, each listed above; a call in it may still panic or never return. [X110, X109]
- `evaluate::evaluate` guarantees: when it returns: "It needs at most a word of stack for each of its bytes." (author's words, on `Computes`). [C15, A14, D12, D13]
- `evaluate::evaluate` never panics, ends, its IO is confined; status `verdict` (crate). [M1, R119, R120, R121, S12]
- `evaluate::visit` is made of `evaluate::unary`, `evaluate::binary`. [X113, X116]
- `evaluate::visit` is called by `evaluate::evaluate` in each iteration of `while let Some(task) = tasks.pop()`, on arm `Task::Visit(part)` of `match task`. [X105]
- Of `evaluate::visit`, its author says: "The last task runs first. A right operand waits on the stack while the left one is computed." (author's words) [A15]
- `evaluate::visit` calls the library's `tasks.push(Task::Emit(MovImm(Rax, n.cast_unsigned())))` on arm `Expr::Const(n)` of `match expr`, and returns its result. (This step comes after an ambiguous call, which may lead somewhere this story doesn't show.) [X112, X111]
- `evaluate::visit` ends with `tasks.push(Task::Emit(MovImm(Rax, n.cast_unsigned())))` on arm `Expr::Const(n)` of `match expr`. [X122]
- `evaluate::visit` calls `unary(op)` on arm `Expr::Un(op, operand)` of `match expr`, in the argument `Task::Emit(unary(op))` of `push`. (This step comes after an ambiguous call, which may lead somewhere this story doesn't show.) [X113, X111]
- `evaluate::visit` calls the library's `tasks.push(Task::Emit(unary(op)))` on arm `Expr::Un(op, operand)` of `match expr`, and does not use its result. (This step comes after an ambiguous call, which may lead somewhere this story doesn't show.) [X114, X111]
- `evaluate::visit` calls the library's `tasks.push(Task::Visit(*operand))` on arm `Expr::Un(op, operand)` of `match expr`, and does not use its result. (This step comes after an ambiguous call, which may lead somewhere this story doesn't show.) [X115, X111]
- `evaluate::visit` ends with `()` on arm `Expr::Un(op, operand)` of `match expr`. [X123]
- `evaluate::visit` calls `binary(op)` on arm `Expr::Bin(op, left, right)` of `match expr`, in the argument `Task::Emit(binary(op))` of `push`. (This step comes after an ambiguous call, which may lead somewhere this story doesn't show.) [X116, X111]
- `evaluate::visit` calls the library's `tasks.push(Task::Emit(binary(op)))` on arm `Expr::Bin(op, left, right)` of `match expr`, and does not use its result. (This step comes after an ambiguous call, which may lead somewhere this story doesn't show.) [X117, X111]
- `evaluate::visit` calls the library's `tasks.push(Task::Emit(Pop(Rcx)))` on arm `Expr::Bin(op, left, right)` of `match expr`, and does not use its result. (This step comes after an ambiguous call, which may lead somewhere this story doesn't show.) [X118, X111]
- `evaluate::visit` calls the library's `tasks.push(Task::Visit(*left))` on arm `Expr::Bin(op, left, right)` of `match expr`, and does not use its result. (This step comes after an ambiguous call, which may lead somewhere this story doesn't show.) [X119, X111]
- `evaluate::visit` calls the library's `tasks.push(Task::Emit(Push(Rax)))` on arm `Expr::Bin(op, left, right)` of `match expr`, and does not use its result. (This step comes after an ambiguous call, which may lead somewhere this story doesn't show.) [X120, X111]
- `evaluate::visit` calls the library's `tasks.push(Task::Visit(*right))` on arm `Expr::Bin(op, left, right)` of `match expr`, and does not use its result. (This step comes after an ambiguous call, which may lead somewhere this story doesn't show.) [X121, X111]
- `evaluate::visit` ends with `()` on arm `Expr::Bin(op, left, right)` of `match expr`. [X124]
- The body of `evaluate::visit` has no other end: 3 in all, each listed above; a call in it may still panic or never return. [X125, X122, X123, X124]
- `evaluate::visit` guarantees: when it returns (`suffices`): for every `code` of `List ℕ`, if `DoesAll code tasks.new` holds, then `DoesAll code (tasks.old ++ [ types.Visit expr ])` holds. [C16, D14]
- `evaluate::visit` guarantees: when it returns (`shrinks`): `turns tasks.new` is less than `turns tasks.old + 4 * nodes expr`. [C17, D15, D16]
- `evaluate::visit` never panics, ends, its IO is confined; status `verdict` (crate). [M1, R147, R148, R149, S13]
- `evaluate::unary` is called by `evaluate::visit` on arm `Expr::Un(op, operand)` of `match expr`. [X113]
- `evaluate::unary` ends with `Neg(Rax)` on arm `UnOp::Neg` of `match op`. [X126]
- `evaluate::unary` ends with `Not(Rax)` on arm `UnOp::Not` of `match op`. [X127]
- The body of `evaluate::unary` has no other end: 2 in all, each listed above. [X128, X126, X127]
- `evaluate::unary` guarantees: when it returns: for every `code` of `List ℕ`, if `Encodes code result` holds, then `SetsRax code 0 λ before. twin.UnOp-eval op (rax before)` holds. [C18, D2, D17, D18, D19]
- `evaluate::unary` never panics, ends, its IO is confined; status `verdict` (crate). [M1, R152, R153, R154, S14]
- `evaluate::binary` is called by `evaluate::visit` on arm `Expr::Bin(op, left, right)` of `match expr`. [X116]
- `evaluate::binary` ends with `Alu(AluOp::Add, Rax, Rcx)` on arm `BinOp::Add` of `match op`. [X129]
- `evaluate::binary` ends with `Alu(AluOp::Sub, Rax, Rcx)` on arm `BinOp::Sub` of `match op`. [X130]
- `evaluate::binary` ends with `Imul(Rax, Rcx)` on arm `BinOp::Mul` of `match op`. [X131]
- `evaluate::binary` ends with `Alu(AluOp::And, Rax, Rcx)` on arm `BinOp::And` of `match op`. [X132]
- `evaluate::binary` ends with `Alu(AluOp::Or, Rax, Rcx)` on arm `BinOp::Or` of `match op`. [X133]
- `evaluate::binary` ends with `Alu(AluOp::Xor, Rax, Rcx)` on arm `BinOp::Xor` of `match op`. [X134]
- The body of `evaluate::binary` has no other end: 6 in all, each listed above. [X135, X129, X130, X131, X132, X133, X134]
- `evaluate::binary` guarantees: when it returns: for every `code` of `List ℕ`, if `Encodes code result` holds, then `SetsRax code 0 λ before. twin.BinOp-eval op (rax before) (rcx before)` holds. [C19, D2, D17, D18, D20, D21]
- `evaluate::binary` never panics, ends, its IO is confined; status `verdict` (crate). [M1, R161, R162, R163, S15]
- `link::link` is made of `assembler::assemble`, `link::print`, `link::exit`, `elf::elf`. [X178, X180, X182, X184]
- `link::link` is called by `compile` once, unguarded. [X175]
- `link::link` calls `assemble(&[MovImm(Rsp, STACK_TOP)])` once, unguarded, and binds its result to `mut code` (`STACK_TOP` is `0x5555_5555_4000` (`examples/exprc/src/elf.rt:14`)). [X178, V45]
- `code` is the result of `assemble(&[MovImm(Rsp, STACK_TOP)])`, known only at run time; it is used in `code.extend_from_slice(body)`, in `code.extend_from_slice(&print())`, in `code.extend_from_slice(&exit(0))`, in the argument `&code` of `elf`. [V103]
- `link::link` calls the library's `code.extend_from_slice(body)` once, unguarded, and does not use its result. [X179]
- `link::link` calls `print()` once, unguarded, in the argument `&print()` of `extend_from_slice`. [X180]
- `link::link` calls the library's `code.extend_from_slice(&print())` once, unguarded, and does not use its result. [X181]
- `link::link` calls `exit(0)` once, unguarded, in the argument `&exit(0)` of `extend_from_slice`. [X182]
- `link::link` calls the library's `code.extend_from_slice(&exit(0))` once, unguarded, and does not use its result. [X183]
- `link::link` calls `elf(&code)` once, unguarded, and returns its result. [X184]
- `link::link` ends with `elf(&code)` always. [X185]
- The body of `link::link` has no other end: 1 in all, each listed above; a call in it may still panic or never return. [X186, X185]
- `link::link` guarantees: when it returns: for every `value` of `U64`, if `Computes body.now value` holds, then `Prints result (line value)` holds. [C25, D12, D24, D25, D26, D27]
- `link::link` never panics, ends, its IO is confined; status `verdict` (crate). [M1, R218, R219, R220, S22]
- `link::print` is made of `link::push_char`, `link::push_number`, `link::print_stack`. [X187, X188, X190]
- `link::print` is called by `link::link` once, unguarded. [X180]
- `link::print` calls `push_char(b'\n')` once, unguarded, and binds its result to `mut code`. [X187]
- `link::print` calls `push_number()` once, unguarded, in the argument `&push_number()` of `extend_from_slice`. [X188]
- `link::print` calls the library's `code.extend_from_slice(&push_number())` once, unguarded, and does not use its result. [X189]
- `link::print` calls `print_stack()` once, unguarded, in the argument `&print_stack()` of `extend_from_slice`. [X190]
- `link::print` calls the library's `code.extend_from_slice(&print_stack())` once, unguarded, and does not use its result. [X191]
- `link::print` ends with `code` always. [X192]
- The body of `link::print` has no other end: 1 in all, each listed above; a call in it may still panic or never return. [X193, X192]
- `link::print` guarantees: when it returns (`runs`): "A total Hoare triple, for code in the file that needs `depth` words of stack." (author's words, on `Triple`). [C26, A18, D28, D29, D26, D18]
- `link::print` never panics, ends, its IO is confined; status `verdict` (crate). [M1, R226, R227, R228, S23]
- `link::push_char` is made of `assembler::assemble`. [X194]
- `link::push_char` is called by `link::print` once, unguarded. [X187]
- `link::push_char` is called by `link::push_number` once, unguarded. [X204]
- `link::push_char` calls `assemble(&[MovImm(Rdx, c as u64), Push(Rdx)])` once, unguarded, and returns its result. [X194]
- `link::push_char` ends with `assemble(&[MovImm(Rdx, c as u64), Push(Rdx)])` always. [X195]
- The body of `link::push_char` has no other end: 1 in all, each listed above; a call in it may still panic or never return. [X196, X195]
- `link::push_char` guarantees: when it returns (`runs`): "A total Hoare triple, for code in the file that needs `depth` words of stack." (author's words, on `Triple`). [C27, A18, D28, D18, D22]
- `link::push_char` guarantees: when it returns (`size`): `length result` is at most `11`. [C28]
- `link::push_char` never panics, ends, its IO is confined; status `verdict` (crate). [M1, R232, R233, R234, S24]
- `link::push_number` is made of `assembler::assemble`, `link::if_negative`, `link::push_digit`, `link::repeat_until_zero`, `link::push_char`. [X197, X198, X199, X205, X201, X202, X204]
- `link::push_number` is called by `link::print` once, unguarded. [X188]
- `link::push_number` calls `assemble(&[Mov(Rbx, Rax)])` once, unguarded, and binds its result to `mut code`. [X197]
- `link::push_number` calls `assemble(&[Neg(Rax)])` once, unguarded, in the argument `&if_negative(Rbx, &assemble(&[Neg(Rax)]))` of `extend_from_slice`. [X198]
- `link::push_number` calls `if_negative(Rbx, &assemble(&[Neg(Rax)]))` once, unguarded, in the argument `&if_negative(Rbx, &assemble(&[Neg(Rax)]))` of `extend_from_slice`. [X199]
- `link::push_number` calls the library's `code.extend_from_slice(&if_negative(Rbx, &assemble(&[Neg(Rax)])))` once, unguarded, and does not use its result. [X200]
- `link::push_number` calls `push_digit()` once, unguarded, in the argument `&repeat_until_zero(Rax, push_digit())` of `extend_from_slice`. [X201]
- `link::push_number` calls `repeat_until_zero(Rax, push_digit())` once, unguarded, in the argument `&repeat_until_zero(Rax, push_digit())` of `extend_from_slice`. [X202]
- `link::push_number` calls the library's `code.extend_from_slice(&repeat_until_zero(Rax, push_digit()))` once, unguarded, and does not use its result. [X203]
- `link::push_number` calls `push_char(b'-')` once, unguarded, in the argument `&if_negative(Rbx, &push_char(b'-'))` of `extend_from_slice`. [X204]
- `link::push_number` calls `if_negative(Rbx, &push_char(b'-'))` once, unguarded, in the argument `&if_negative(Rbx, &push_char(b'-'))` of `extend_from_slice`. [X205]
- `link::push_number` calls the library's `code.extend_from_slice(&if_negative(Rbx, &push_char(b'-')))` once, unguarded, and does not use its result. [X206]
- `link::push_number` ends with `code` always. [X207]
- The body of `link::push_number` has no other end: 1 in all, each listed above; a call in it may still panic or never return. [X208, X207]
- `link::push_number` guarantees: when it returns (`runs`): "A total Hoare triple, for code in the file that needs `depth` words of stack." (author's words, on `Triple`). [C29, A18, D28, D30, D18, D31]
- `link::push_number` never panics, ends, its IO is confined; status `verdict` (crate). [M1, R247, R248, R249, S25]
- `link::if_negative` is made of `assembler::assemble`. [X228]
- `link::if_negative` is called by `link::push_number` at 2 call sites, each unguarded. [X199, X205]
- `link::if_negative` is called by `link::print_and_pop` once, unguarded. [X218]
- `link::if_negative` calls `assemble(&[Test(r), JumpIf(Cond::NonNegative, body.len() as i8)])` once, unguarded, and binds its result to `mut code`. [X228]
- `link::if_negative` calls the library's `code.extend_from_slice(body)` once, unguarded, and does not use its result. [X229]
- `link::if_negative` ends with `code` always. [X230]
- The body of `link::if_negative` has no other end: 1 in all, each listed above; a call in it may still panic or never return. [X231, X230]
- `link::if_negative` guarantees: its `ghost` clause (`pre`): `State → Type 0` (original). [C37, D37]
- `link::if_negative` guarantees: its `ghost` clause (`depth`): `ℕ` (original). [C38]
- `link::if_negative` guarantees: its `ghost` clause (`post`): `(before after : State) → Type 0` (original). [C39, D37]
- `link::if_negative` needs: it needs (`short`): `length body.now` is less than `128`. [C40]
- `link::if_negative` needs: it needs (`taken`): for every `x` of `Setting`, every `rest` of `Code`, every `before` of `State`, every `start` of `Process`, if `IsAt x start (body.now ++ rest) before.registers before.stack before.trace` holds, then if `pre before` holds, and `is_negative (value before r)` is `true`, then if `length before.stack + depth` is at most `length x.file`, then `Reaches x.setup.config writes_succeed start λ end. (after : State) × IsAt x end rest after.registers after.stack after.trace × post before after` holds (`Triple` unfolded once). [C41, D28, D38, D27]
- `link::if_negative` needs: it needs (`skipped`): for every `s` of `State`, if `pre s` holds, then if `is_negative (value s r)` is `false`, then `post s s` holds. [C42, D37, D38, D27]
- `link::if_negative` guarantees: when it returns (`runs`): for every `x` of `Setting`, every `rest` of `Code`, every `before` of `State`, every `start` of `Process`, if `IsAt x start (result ++ rest) before.registers before.stack before.trace` holds, then if `pre before` holds, then if `length before.stack + depth` is at most `length x.file`, then `Reaches x.setup.config writes_succeed start λ end. (after : State) × IsAt x end rest after.registers after.stack after.trace × post before after` holds (`Triple` unfolded once). [C43, D28]
- `link::if_negative` guarantees: when it returns (`size`): `length result` is at most `length body.now + 6`. [C44]
- `link::if_negative` never panics, ends, its IO is confined; status `verdict` (crate). [M1, R293, R294, R295, S30]
- `link::push_digit` is made of `assembler::assemble`. [X209]
- `link::push_digit` is called by `link::push_number` once, unguarded. [X201]
- `link::push_digit` calls `assemble(…)` once, unguarded, and returns its result. [X209]
- `link::push_digit` ends with `assemble(&[ MovImm(Rdx, 0), MovImm(Rcx, 10), Div(Rcx), MovImm(Rcx, b'0' as u64), Alu(AluOp::Add, Rdx, Rcx), Push(Rdx), ])` always. [X210]
- The body of `link::push_digit` has no other end: 1 in all, each listed above; a call in it may still panic or never return. [X211, X210]
- `link::push_digit` guarantees: when it returns (`runs`): "A total Hoare triple, for code in the file that needs `depth` words of stack." (author's words, on `Triple`). [C30, A18, D28, D32, D18, D33, D22, D34]
- `link::push_digit` guarantees: when it returns (`size`): `length result` is at most `39`. [C31]
- `link::push_digit` never panics, ends, its IO is confined; status `verdict` (crate). [M1, R257, R258, R259, S26]
- `link::repeat_until_zero` is made of `assembler::encode`. [X232, X234]
- `link::repeat_until_zero` is called by `link::push_number` once, unguarded. [X202]
- `link::repeat_until_zero` is called by `link::print_stack` once, unguarded. [X213]
- Of `link::repeat_until_zero`, its author says: "One turn needs `need` words of stack, and the whole loop needs `depth`." (author's words) [A20]
- `link::repeat_until_zero` calls `encode(&mut body, Test(r))` once, unguarded, and does not use its result. [X232]
- `link::repeat_until_zero` calls `encode(&mut body, JumpIf(Cond::NotEqual, -distance))` once, unguarded, and does not use its result. [X234]
- `link::repeat_until_zero` ends with `body` always. [X235]
- The body of `link::repeat_until_zero` has no other end: 1 in all, each listed above; a call in it may still panic or never return. [X236, X235]
- `link::repeat_until_zero` guarantees: its `ghost` clause (`invariant`): `(start now : State) → Type 0` (original). [C45, D37]
- `link::repeat_until_zero` guarantees: its `ghost` clause (`measure`): `State → ℕ` (original). [C46, D37]
- `link::repeat_until_zero` guarantees: its `ghost` clause (`need`): `ℕ` (original). [C47]
- `link::repeat_until_zero` guarantees: its `ghost` clause (`depth`): `ℕ` (original). [C48]
- `link::repeat_until_zero` guarantees: its `ghost` clause (`post`): `(start end : State) → Type 0` (original). [C49, D37]
- `link::repeat_until_zero` needs: it needs (`short`): `length body + 6` is less than `128`. [C50]
- `link::repeat_until_zero` needs: it needs (`turn`): for every `start` of `State`, `Triple (invariant start) body need (λ before after. let left = unsigned (value after r) in (0 < left → invariant start after × (measure after < measure before)) × (left ≡ 0 → post start after))` holds. [C51, D37, D28, D34, D27]
- `link::repeat_until_zero` needs: it needs (`room`): for every `start`, `now` of `State`, if `invariant start now` holds, then `length now.stack + need` is at most `length start.stack + depth`. [C52, D37]
- `link::repeat_until_zero` guarantees: when it returns (`runs`): for every `x` of `Setting`, every `rest` of `Code`, every `before` of `State`, every `start` of `Process`, if `IsAt x start (result ++ rest) before.registers before.stack before.trace` holds, then if `invariant before before` holds, then if `length before.stack + depth` is at most `length x.file`, then `Reaches x.setup.config writes_succeed start λ end. (after : State) × IsAt x end rest after.registers after.stack after.trace × post before after` holds (`Triple` unfolded once). [C53, D28]
- `link::repeat_until_zero` never panics, ends, its IO is confined; status `verdict` (crate). [M1, R301, R302, R303, S31]
- `link::print_stack` is made of `link::print_and_pop`, `link::repeat_until_zero`. [X212, X213]
- `link::print_stack` is called by `link::print` once, unguarded. [X190]
- `link::print_stack` calls `print_and_pop()` once, unguarded, in the argument `print_and_pop()` of `repeat_until_zero`. [X212]
- `link::print_stack` calls `repeat_until_zero(Rax, print_and_pop())` once, unguarded, and returns its result. [X213]
- `link::print_stack` ends with `repeat_until_zero(Rax, print_and_pop())` always. [X214]
- The body of `link::print_stack` has no other end: 1 in all, each listed above; a call in it may still panic or never return. [X215, X214]
- `link::print_stack` guarantees: when it returns (`runs`): "A total Hoare triple, for code in the file that needs `depth` words of stack." (author's words, on `Triple`). [C32, A18, D28, D29, D35]
- `link::print_stack` never panics, ends, its IO is confined; status `verdict` (crate). [M1, R262, R263, R264, S27]
- `link::print_and_pop` is made of `assembler::assemble`, `link::exit`, `link::if_negative`. [X216, X220, X217, X218]
- `link::print_and_pop` is called by `link::print_stack` once, unguarded. [X212]
- Of `link::print_and_pop`, its author says: "It exits with 1 if the write returns less than its count, which is still in `rdx`." (author's words) [A19]
- `link::print_and_pop` calls `assemble(…)` once, unguarded, and binds its result to `mut code` (`WRITE` is `1` (`examples/exprc/src/link.rt:20`); `OUTPUT` is `1` (`examples/exprc/src/link.rt:22`)). [X216, V107, V108]
- `link::print_and_pop` calls `exit(1)` once, unguarded, in the argument `&if_negative(Rax, &exit(1))` of `extend_from_slice`. [X217]
- `link::print_and_pop` calls `if_negative(Rax, &exit(1))` once, unguarded, in the argument `&if_negative(Rax, &exit(1))` of `extend_from_slice`. [X218]
- `link::print_and_pop` calls the library's `code.extend_from_slice(&if_negative(Rax, &exit(1)))` once, unguarded, and does not use its result. [X219]
- `link::print_and_pop` calls `assemble(&[ Pop(Rcx), MovImm(Rax, STACK_TOP), Alu(AluOp::Sub, Rax, Rsp), ])` once, unguarded, in the argument `&assemble(&[ Pop(Rcx), MovImm(Rax, STACK_TOP), Alu(AluOp::Sub, Rax, Rsp), ])` of `extend_from_slice` (`STACK_TOP` is `0x5555_5555_4000` (`examples/exprc/src/elf.rt:14`)). [X220, V45]
- `link::print_and_pop` calls the library's `extend_from_slice(…)` once, unguarded, and does not use its result. [X221]
- `link::print_and_pop` ends with `code` always. [X222]
- The body of `link::print_and_pop` has no other end: 1 in all, each listed above; a call in it may still panic or never return. [X223, X222]
- `link::print_and_pop` guarantees: when it returns (`runs`): for every `done` of `List ℕ`, `Triple (λ before. (before.stack ≢ []) × Wrote done before.trace) result 0 (λ before after. Wrote (done ++ low_bytes (take 1 before.stack)) after.trace × (after.stack ≡ drop 1 before.stack) × (unsigned (rax after) ≡ 8 * length after.stack))` holds. [C33, D28, D29, D35, D18, D34]
- `link::print_and_pop` guarantees: when it returns (`size`): `length result` is at most `93`. [C34]
- `link::print_and_pop` never panics, ends, its IO is confined; status `verdict` (crate). [M1, R279, R280, R281, S28]
- `link::exit` is made of `assembler::assemble`. [X224]
- `link::exit` is called by `link::link` once, unguarded. [X182]
- `link::exit` is called by `link::print_and_pop` once, unguarded. [X217]
- `link::exit` calls `assemble(&[MovImm(Rax, EXIT_GROUP), MovImm(Rdi, status), Syscall])` once, unguarded, and returns its result (`EXIT_GROUP` is `231` (`examples/exprc/src/link.rt:21`)). [X224, V110]
- `link::exit` ends with `assemble(&[MovImm(Rax, EXIT_GROUP), MovImm(Rdi, status), Syscall])` always. [X225]
- The body of `link::exit` has no other end: 1 in all, each listed above; a call in it may still panic or never return. [X226, X225]
- `link::exit` guarantees: when it returns (`runs`): for every `x` of `Setting`, every `rest` of `Code`, every `before` of `State`, every `start` of `Process`, if `IsAt x start (result ++ rest) before.registers before.stack before.trace` holds, then `Total x86Isa x.setup.config linux writes_succeed start λ _ trace ended. (trace ≡ before.trace) × (ended ≡ exited status)` holds (`Exits` unfolded once). [C35, D36]
- `link::exit` guarantees: when it returns (`size`): `length result` is at most `24`. [C36]
- `link::exit` never panics, ends, its IO is confined; status `verdict` (crate). [M1, R285, R286, R287, S29]
- `elf::elf` is made of `elf::header`. [X82]
- `elf::elf` is called by `link::link` once, unguarded. [X184]
- Of `elf::elf`, its author says: "A file that doesn't end below its stack counts as running out of memory." (author's words) [A12]
- `elf::elf` calls the library's `out_of_memory()` when `code.len() as u64 > STACK_TOP`, and does not use its result. [X79]
- `size` is bound to `HEADERS + code.len() as u64`; it is used in `(8 * size / PAGE + 1) * PAGE`, in the condition `BASE + size + stack > STACK_TOP`, in the argument `size` of `header`. [V50]
- `stack` is bound to `(8 * size / PAGE + 1) * PAGE`; it is used in the condition `BASE + size + stack > STACK_TOP`, and in the argument `stack` of `header`. [V51]
- `elf::elf` calls the library's `out_of_memory()` when `BASE + size + stack > STACK_TOP`, and does not use its result. [X81]
- `elf::elf` calls `header(size, stack)` once, unguarded, and binds its result to `mut file`. [X82]
- `elf::elf` calls the library's `file.extend_from_slice(code)` once, unguarded, and does not use its result. [X83]
- `elf::elf` ends with `file` always. [X84]
- The body of `elf::elf` has no other end: 1 in all, each listed above; a call in it may still panic or never return. [X85, X84]
- `elf::elf` guarantees: when it returns: for some `head` of `List ℕ`, for some `stack` of `ℕ`, the result is `head ++ code.now`, and `length head` is `types.elf-HEADERS`, and `Fits (length result) stack` holds, and `Parses result stack` holds. [C10, D9, D10]
- `elf::elf` never panics, ends, its IO is confined; status `verdict` (crate). [M1, R89, R90, R91, S9]
- `elf::header` is made of `elf::fields`. [X87, X88, X89, X90, X91, X92, X93, X94, X95]
- `elf::header` is called by `elf::elf` once, unguarded. [X82]
- `elf::header` calls the macro `vec![0x7F, b'E', b'L', b'F', 2, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0]` once, unguarded, and binds its result to `mut out`. [X86]
- `out` is the result of `vec![0x7F, b'E', b'L', b'F', 2, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0]`, known only at run time; it is used in the argument `&mut out` of `fields`, and in the returned value `out`. [V62]
- `elf::header` calls `fields(&mut out, 2, &[ET_EXEC, EM_X86_64])` once, unguarded, and does not use its result (`ET_EXEC` is `2` (`examples/exprc/src/elf.rt:22`); `EM_X86_64` is `62` (`examples/exprc/src/elf.rt:23`)). [X87, V53, V54]
- `elf::header` calls `fields(&mut out, 4, &[1])` once, unguarded, and does not use its result. [X88]
- `elf::header` calls `fields(&mut out, 8, &[BASE + HEADERS, FILE_HEADER, 0])` once, unguarded, and does not use its result (`BASE` is `0x40_0000` (`examples/exprc/src/elf.rt:16`); `HEADERS` is `FILE_HEADER + 2 * SEGMENT_HEADER` (`examples/exprc/src/elf.rt:20`), which rad2v does not compute; `FILE_HEADER` is `64` (`examples/exprc/src/elf.rt:18`)). [X89, V48, V46, V55]
- `elf::header` calls `fields(&mut out, 4, &[0])` once, unguarded, and does not use its result. [X90]
- `elf::header` calls `fields(&mut out, 2, &[FILE_HEADER, SEGMENT_HEADER, 2, 0, 0, 0])` once, unguarded, and does not use its result (`SEGMENT_HEADER` is `56` (`examples/exprc/src/elf.rt:19`)). [X91, V56]
- `elf::header` calls `fields(&mut out, 4, &[PT_LOAD, READ_EXECUTE])` once, unguarded, and does not use its result (`PT_LOAD` is `1` (`examples/exprc/src/elf.rt:24`); `READ_EXECUTE` is `0b101` (`examples/exprc/src/elf.rt:25`), which rad2v does not compute). [X92, V57, V58]
- `elf::header` calls `fields(&mut out, 8, &[0, BASE, BASE, size, size, PAGE])` once, unguarded, and does not use its result (`PAGE` is `4096` (`examples/exprc/src/elf.rt:17`)). [X93, V47]
- `elf::header` calls `fields(&mut out, 4, &[PT_LOAD, READ_WRITE])` once, unguarded, and does not use its result (`READ_WRITE` is `0b110` (`examples/exprc/src/elf.rt:26`), which rad2v does not compute). [X94, V59]
- `elf::header` calls `fields( &mut out, 8, &[0, STACK_TOP - stack, STACK_TOP - stack, 0, stack, PAGE], )` once, unguarded, and does not use its result (`STACK_TOP` is `0x5555_5555_4000` (`examples/exprc/src/elf.rt:14`)). [X95, V45]
- `elf::header` ends with `out` always. [X96]
- The body of `elf::header` has no other end: 1 in all, each listed above; a call in it may still panic or never return. [X97, X96]
- `elf::header` needs: it needs: `stack % elf-PAGE` is `0`, and `8 * size` is less than `stack`, and `elf-BASE + size + stack` is at most `elf-STACK_TOP` (`Fits` unfolded once). [C11, D9]
- `elf::header` guarantees: when it returns (`size`): `length result` is `types.elf-HEADERS`. [C12]
- `elf::header` guarantees: when it returns (`parses`): for every `code` of `List ℕ`, if `length (result ++ code)` is `size`, then `Parses (result ++ code) stack` holds. [C13, D10]
- `elf::header` never panics, ends, its IO is confined; status `verdict` (crate). [M1, R102, R103, R104, S10]
- `elf::fields` is made of `assembler::little_endian`. [X98]
- `elf::fields` is called by `elf::header` at 9 call sites, each unguarded. [X87, X88, X89, X90, X91, X92, X93, X94, X95]
- Of `elf::fields`, its author says: "Numbers that take `width` bytes each." (author's words) [A13]
- `elf::fields` repeats `while let [first, rest @ ..] = values`; it leaves the loop when `values` does not match `[first, rest @ ..]`. [X99]
- `rest` is bound to `values` through the pattern `[first, rest @ ..]`; it is used in `rest`, which is assigned to `values`. [V67]
- `elf::fields` calls `little_endian(out, width, *first)` in each iteration of `while let [first, rest @ ..] = values`, and does not use its result. [X98]
- `values` is set to `rest`, which reads `rest`; `values` is in the condition of `while let [first, rest @ ..] = values`. [V68]
- `elf::fields` ends with `()` after the loop `while let [first, rest @ ..] = values` ends. [X100]
- The body of `elf::fields` has no other end: 1 in all, each listed above; a call in it may still panic or never return. [X101, X100]
- `elf::fields` guarantees: when it returns: for some `bytes` of `List ℕ`, `out.new` is `out.old ++ bytes`, and `as_bytes bytes` is `flatMap (bytes_of width) values.now`. [C14, D7, D8, D11]
- `elf::fields` never panics, ends, its IO is confined; status `verdict` (crate). [M1, R106, R107, R108, S11]

#### Process `elf::elf`

- `elf::elf` promises: when it returns: for some `head` of `List ℕ`, for some `stack` of `ℕ`, the result is `head ++ code.now`, and `length head` is `types.elf-HEADERS`, and `Fits (length result) stack` holds, and `Parses result stack` holds. [C10, D9, D10]

#### Process `evaluate::evaluate`

- `evaluate::evaluate` promises: when it returns: "It needs at most a word of stack for each of its bytes." (author's words, on `Computes`). [C15, A14, D12, D13]

#### Process `expr::free`

- `expr::free` promises: `expr::free` has no clause and no mark of its own: Rattle's default promise (no undefined behavior, no IO of its own) and its crate's marks apply. [M2]
- `expr::free` repeats `while let Some(expr) = exprs.pop()`; it leaves the loop when `exprs.pop()` does not match `Some(expr)`. [X165]
- `expr::free` calls the library's `exprs.push(*left)` in each iteration of `while let Some(expr) = exprs.pop()`, on arm `Expr::Bin(_, left, right)` of `match expr`, and does not use its result. [X162]
- `expr::free` calls the library's `exprs.push(*right)` in each iteration of `while let Some(expr) = exprs.pop()`, on arm `Expr::Bin(_, left, right)` of `match expr`, and does not use its result. [X163]
- `expr::free` calls the library's `exprs.destroy_empty()` after the loop `while let Some(expr) = exprs.pop()` ends, and does not use its result. [X164]
- `expr::free` ends with `()` after the loop `while let Some(expr) = exprs.pop()` ends. [X166]
- The body of `expr::free` has no other end: 1 in all, each listed above; a call in it may still panic or never return. [X167, X166]
- `expr::free` guarantees: `expr::free` has no clause and no mark of its own: Rattle's default promise (no undefined behavior, no IO of its own) and its crate's marks apply. [M2]
- `expr::free` never panics, ends, its IO is confined; status `verdict` (crate). [M1, R195, R196, R197, S19]

#### Process `expr::Expr::eval`

- `expr::Expr::eval` promises: when it returns: `word result` is `twin.eval self.now`. [C22, D13, D22]
- `expr::Expr::eval` is made of `expr::UnOp::eval`, `expr::BinOp::eval`. [X152, X155]
- Of `expr::Expr::eval`, its author says: "It recurses, so the compiler never calls it." (author's words) [A16]
- `expr::Expr::eval` calls `n.cast_unsigned()` (ambiguous: 16 candidates) on arm `Expr::Const(n)` of `match self`, and returns its result. [X150]
- `expr::Expr::eval` ends with `n.cast_unsigned()` on arm `Expr::Const(n)` of `match self`. [X156]
- `expr::Expr::eval` calls `operand.eval()` on arm `Expr::Un(op, operand)` of `match self`. (This step comes after an ambiguous call, which may lead somewhere this story doesn't show.) [X151, X150]
- `expr::Expr::eval` calls `op.eval(operand.eval())` on arm `Expr::Un(op, operand)` of `match self`, and returns its result. (This step comes after an ambiguous call, which may lead somewhere this story doesn't show.) [X152, X150]
- `expr::Expr::eval` ends with `op.eval(operand.eval())` on arm `Expr::Un(op, operand)` of `match self`. [X157]
- `expr::Expr::eval` calls `left.eval()` on arm `Expr::Bin(op, left, right)` of `match self`. (This step comes after an ambiguous call, which may lead somewhere this story doesn't show.) [X153, X150]
- `expr::Expr::eval` calls `right.eval()` on arm `Expr::Bin(op, left, right)` of `match self`. (This step comes after an ambiguous call, which may lead somewhere this story doesn't show.) [X154, X150]
- `expr::Expr::eval` calls `op.eval(left.eval(), right.eval())` on arm `Expr::Bin(op, left, right)` of `match self`, and returns its result. (This step comes after an ambiguous call, which may lead somewhere this story doesn't show.) [X155, X150]
- `expr::Expr::eval` ends with `op.eval(left.eval(), right.eval())` on arm `Expr::Bin(op, left, right)` of `match self`. [X158]
- The body of `expr::Expr::eval` has no other end: 3 in all, each listed above; a call in it may still panic or never return. [X159, X156, X157, X158]
- `expr::Expr::eval` guarantees: when it returns: `word result` is `twin.eval self.now`. [C22, D13, D22]
- `expr::Expr::eval` never panics, ends, its IO is confined; status `verdict` (crate). [M1, R183, R184, R185, S18]
- `expr::UnOp::eval` is called by `expr::Expr::eval` on arm `Expr::Un(op, operand)` of `match self`. [X152]
- `expr::UnOp::eval` calls the library's `x.wrapping_neg()` on arm `UnOp::Neg` of `match self`, and returns its result. [X136]
- `expr::UnOp::eval` ends with `x.wrapping_neg()` on arm `UnOp::Neg` of `match self`. [X137]
- `expr::UnOp::eval` ends with `!x` on arm `UnOp::Not` of `match self`. [X138]
- The body of `expr::UnOp::eval` has no other end: 2 in all, each listed above; a call in it may still panic or never return. [X139, X137, X138]
- `expr::UnOp::eval` guarantees: when it returns: `word result` is `twin.UnOp-eval self (word x)`. [C20, D19, D22]
- `expr::UnOp::eval` never panics, ends, its IO is confined; status `verdict` (crate). [M1, R165, R166, R167, S16]
- `expr::BinOp::eval` is called by `expr::Expr::eval` on arm `Expr::Bin(op, left, right)` of `match self`. [X155]
- `expr::BinOp::eval` calls the library's `x.wrapping_add(y)` on arm `BinOp::Add` of `match self`, and returns its result. [X140]
- `expr::BinOp::eval` ends with `x.wrapping_add(y)` on arm `BinOp::Add` of `match self`. [X143]
- `expr::BinOp::eval` calls the library's `x.wrapping_sub(y)` on arm `BinOp::Sub` of `match self`, and returns its result. [X141]
- `expr::BinOp::eval` ends with `x.wrapping_sub(y)` on arm `BinOp::Sub` of `match self`. [X144]
- `expr::BinOp::eval` calls the library's `x.wrapping_mul(y)` on arm `BinOp::Mul` of `match self`, and returns its result. [X142]
- `expr::BinOp::eval` ends with `x.wrapping_mul(y)` on arm `BinOp::Mul` of `match self`. [X145]
- `expr::BinOp::eval` ends with `x & y` on arm `BinOp::And` of `match self`. [X146]
- `expr::BinOp::eval` ends with `x | y` on arm `BinOp::Or` of `match self`. [X147]
- `expr::BinOp::eval` ends with `x ^ y` on arm `BinOp::Xor` of `match self`. [X148]
- The body of `expr::BinOp::eval` has no other end: 6 in all, each listed above; a call in it may still panic or never return. [X149, X143, X144, X145, X146, X147, X148]
- `expr::BinOp::eval` guarantees: when it returns: `word result` is `twin.BinOp-eval self (word x) (word y)`. [C21, D21, D22]
- `expr::BinOp::eval` never panics, ends, its IO is confined; status `verdict` (crate). [M1, R171, R172, R173, S17]

#### Process `interpret`

- `interpret` promises: when it returns: the result is `twin.interpret expr.now`. [C23, D23]
- `interpret` is made of `expr::Expr::eval`. [X168]
- Of `interpret`, its author says: "What a compiled program should print." (author's words) [A17]
- `interpret` calls `expr.eval()` once, unguarded, and calls `.to_string` on its result in `expr.eval().cast_signed().to_string()`. [X168]
- `interpret` calls `expr.eval().cast_signed().to_string()` (ambiguous: 3 candidates) once, unguarded, and binds its result to `mut text`. [X170]
- `interpret` calls `text.push('\n')` (ambiguous: 11 candidates) once, unguarded, and does not use its result. (This step comes after an ambiguous call, which may lead somewhere this story doesn't show.) [X171, X170]
- `interpret` ends with `text` always. [X172]
- The body of `interpret` has no other end: 1 in all, each listed above; a call in it may still panic or never return. [X173, X172]
- `interpret` guarantees: when it returns: the result is `twin.interpret expr.now`. [C23, D23]
- `interpret` never panics, ends, its IO is confined; status `verdict` (crate). [M1, R202, R203, R204, S20]

#### Process `link::link`

- `link::link` promises: when it returns: for every `value` of `U64`, if `Computes body.now value` holds, then `Prints result (line value)` holds. [C25, D12, D24, D25, D26, D27]

</details>

## 2. Parts

<details>
<summary><code>cli</code>: 10 functions</summary>

### `main` (`examples/exprc/cli/src/main.rt:20`, crate `examples/exprc/cli`)

`main` calls `read_input`, `parse`, `write_all`, `compile`, and ends with `IO_FAILED` or `BAD_SYNTAX` or `COMPILED`. [X237, X238, X239, X241, X243, X244, X245, X246]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| may | `main` is marked `#[unconfined]`: it may exit and do any IO. | `#[unconfined]` | M3 | `verdict` |
| may | rad2v reads `main`'s claim as `safe`: its contract states no result, only Rattle's default promise of no undefined behavior (rule claim.safe). | rule `claim.safe` | R314 | `verdict` |
| may | rad2v reads `main`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end). | rule `behavior.may-panic-may-not-end` | R315 | `verdict` |
| may | rad2v reads `main`'s IO as unconfined: it may exit and do any IO (rule io.unconfined). | rule `io.unconfined` | R316 | `verdict` |
| status | Proved (crate verdict): `main` is part of crate `examples/exprc/cli`, whose verdict build succeeded. | the build's evidence, under Proof | S32 | `verdict` |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `read_input()` | once, unguarded | and binds its result to `Ok(text)` | resolved to `read_input` | X237, R305 |
| `parse(&text)` | when `read_input()` matches `Ok(text)` | and binds its result to `Some(expr)` | resolved to `parse::parse` | X238, R307 |
| `write_all(MESSAGES, b"usage: echo 1 2 add 7 mul neg \| cli > program\n")` | when `read_input()` matches `Ok(text)`, when `parse(&text)` does not match `Some(expr)` | and does not use its result | resolved to `write_all` | X239, R308 |
| `write_all( MESSAGES, b"It takes signed 64-bit integers and neg, not, add, sub, mul, and, or, xor.\n", )` | when `read_input()` matches `Ok(text)`, when `parse(&text)` does not match `Some(expr)` | and does not use its result | resolved to `write_all` | X240, R309 |
| `compile(expr)` | when `read_input()` matches `Ok(text)`, when `parse(&text)` matches `Some(expr)` | in the argument `&compile(expr)` of `write_all` | resolved to `compile` | X241, R311 |
| `write_all(OUTPUT, &compile(expr))` | when `read_input()` matches `Ok(text)`, when `parse(&text)` matches `Some(expr)` | as the scrutinee of `match write_all(OUTPUT, &compile(expr))` | resolved to `write_all` | X242, R310 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `IO_FAILED` | when `read_input()` does not match `Ok(text)` | return | X243 |
| `BAD_SYNTAX` | when `read_input()` matches `Ok(text)`, when `parse(&text)` does not match `Some(expr)` | return | X244 |
| `COMPILED` | when `read_input()` matches `Ok(text)`, when `parse(&text)` matches `Some(expr)`, on arm `Ok(())` of `match write_all(OUTPUT, &compile(expr))` | tail | X245 |
| `IO_FAILED` | when `read_input()` matches `Ok(text)`, when `parse(&text)` matches `Some(expr)`, on arm `Err(_)` of `match write_all(OUTPUT, &compile(expr))` | tail | X246 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `text` | `text` is bound to `read_input()` through the pattern `Ok(text)`; it is used in the argument `&text` of `parse`. | V124 |
| `expr` | `expr` is bound to `parse(&text)` through the pattern `Some(expr)`; it is used in the argument `&compile(expr)` of `write_all`. | V125 |
| `IO_FAILED` | `IO_FAILED` is `2` (`examples/exprc/cli/src/main.rt:18`). | V119 |
| `MESSAGES` | `MESSAGES` is `2` (`examples/exprc/cli/src/main.rt:14`). | V120 |
| `BAD_SYNTAX` | `BAD_SYNTAX` is `1` (`examples/exprc/cli/src/main.rt:17`). | V121 |
| `OUTPUT` | `OUTPUT` is `1` (`examples/exprc/cli/src/main.rt:13`). | V122 |
| `COMPILED` | `COMPILED` is `0` (`examples/exprc/cli/src/main.rt:16`). | V123 |

### `read_input` (`examples/exprc/cli/src/main.rt:39`, crate `examples/exprc/cli`)

`read_input` calls `Vec::new`, `io::read`, `extend_from_slice`, and ends with `Ok(text)`. [X248, X249, X250, X252, X253]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| does | `read_input` repeats `loop`, which has no condition; it leaves the loop only by `return Ok(text)` and 1 `?`. | `loop` | X251 | n/a (code) |
| does | The contract of the library's `io::read` says, after each system call: `specs.io.Own (specs.io.Reads file (length buffer.old) io.old) io.log`, with `file` = `INPUT` = `0` (`STANDARD_INPUT` in the callee's file). | `io::read(INPUT, &mut buffer)` and the callee's clause | X249, X255, C54, V130 | n/a (code) |
| may | `read_input` is marked `#[unconfined]`: it may exit and do any IO. | `#[unconfined]` | M4 | `verdict` |
| may | rad2v reads `read_input`'s claim as `safe`: its contract states no result, only Rattle's default promise of no undefined behavior (rule claim.safe). | rule `claim.safe` | R321 | `verdict` |
| may | rad2v reads `read_input`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end). | rule `behavior.may-panic-may-not-end` | R322 | `verdict` |
| may | rad2v reads `read_input`'s IO as unconfined: it may exit and do any IO (rule io.unconfined). | rule `io.unconfined` | R323 | `verdict` |
| status | Proved (crate verdict): `read_input` is part of crate `examples/exprc/cli`, whose verdict build succeeded. | the build's evidence, under Proof | S33 | `verdict` |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `Vec::new()` | once, unguarded | and binds its result to `mut text` | resolved (library) | X248, R317 |
| `io::read(INPUT, &mut buffer)` | in each iteration of `loop` | `?` ends `read_input` with its error | resolved (library) | X249, R318 |
| `text.extend_from_slice(&buffer[..count])` | in each iteration of `loop`, when `count == 0` is false | and does not use its result | by type (library) | X250, R320 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| the error of 'io::read(INPUT, &mut buffer)' | in each iteration of `loop` | try | X252 |
| `Ok(text)` | if the `?` exit above did not happen, and in each iteration of `loop`, when `count == 0` | return | X253, X252 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `text` | `text` is the result of `Vec::new()`, known only at run time; it is used in the argument `text` of `Ok`, and in `text.extend_from_slice(&buffer[..count])`. | V127 |
| `buffer` | `buffer` starts as `[0; 4096]` (an array of 4096 copies of `0`); it is used in the argument `&mut buffer` of `io::read`, and in the argument `&buffer[..count]` of `extend_from_slice`. | V128 |
| `count` | `count` is the result of `io::read(INPUT, &mut buffer)?`, known only at run time; it is used in the condition `count == 0`, and in the argument `&buffer[..count]` of `extend_from_slice`. | V129 |
| `INPUT` | `INPUT` is `0` (`examples/exprc/cli/src/main.rt:12`). | V126 |

### `parse::parse` (`examples/exprc/cli/src/parse.rt:9`, crate `examples/exprc/cli`)

`parse::parse` calls `Vec::new`, `is_space`, `push`, `len`, `read_word`, 2 more, and ends with `whole`. [X263, X265, X266, X267, X270, X273, X274, X276]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| does | `parse::parse` repeats `while let [byte, rest @ ..] = text`; it leaves the loop when `text` does not match `[byte, rest @ ..]`. | `while let [byte, rest @ ..] = text` | X275 | n/a (code) |
| promises | `parse::parse` has no clause and no mark of its own: Rattle's default promise (no undefined behavior, no IO of its own) and its crate's marks apply. | no clause | M6 | `verdict` |
| may | rad2v reads `parse::parse`'s claim as `safe`: its contract states no result, only Rattle's default promise of no undefined behavior (rule claim.safe). | rule `claim.safe` | R342 | `verdict` |
| may | rad2v reads `parse::parse`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end). | rule `behavior.may-panic-may-not-end` | R343 | `verdict` |
| may | rad2v reads `parse::parse`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R344 | `verdict` |
| status | Proved (crate verdict): `parse::parse` is part of crate `examples/exprc/cli`, whose verdict build succeeded. | the build's evidence, under Proof | S35 | `verdict` |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `Vec::new()` | once, unguarded | and binds its result to `mut stack` | resolved (library) | X263, R330 |
| `Vec::new()` | once, unguarded | and binds its result to `mut word` | resolved (library) | X264, R331 |
| `is_space(*byte)` | in each iteration of `while let [byte, rest @ ..] = text` | in the condition `!is_space(*byte)` | resolved to `parse::is_space` | X265, R332 |
| `word.push(*byte)` | in each iteration of `while let [byte, rest @ ..] = text`, when `!is_space(*byte)` | and does not use its result | by type (library) | X266, R333 |
| `word.len()` | in each iteration of `while let [byte, rest @ ..] = text` | in the condition `word.len() > 0 && (is_space(*byte) \|\| rest.len() == 0)` | by type (library) | X267, R334 |
| `is_space(*byte)` | in each iteration of `while let [byte, rest @ ..] = text`, when `word.len() > 0` | in the condition `word.len() > 0 && (is_space(*byte) \|\| rest.len() == 0)` | resolved to `parse::is_space` | X268, R335 |
| `rest.len()` | in each iteration of `while let [byte, rest @ ..] = text`, when `word.len() > 0`, when `is_space(*byte)` is false | in the condition `word.len() > 0 && (is_space(*byte) \|\| rest.len() == 0)` | ambiguous: 104 candidates, listed in the `.rad2v` | X269, R336 |
| `read_word(&mut stack, &word)` | in each iteration of `while let [byte, rest @ ..] = text`, when `word.len() > 0 && (is_space(*byte) \|\| rest.len() == 0)`, when `fine` | as an operand of `fine && read_word(&mut stack, &word)` | resolved to `parse::read_word` | X270, R337 |
| `Vec::new()` | in each iteration of `while let [byte, rest @ ..] = text`, when `word.len() > 0 && (is_space(*byte) \|\| rest.len() == 0)` | in the value assigned to `word` | resolved (library) | X271, R338 |
| `stack.len()` | after the loop `while let [byte, rest @ ..] = text` ends, when `fine` | in the condition `fine && stack.len() == 1` | by type (library) | X272, R339 |
| `stack.pop()` | after the loop `while let [byte, rest @ ..] = text` ends, when `fine && stack.len() == 1` | and binds its result to `whole` | by type (library) | X273, R340 |
| `free(stack)` | after the loop `while let [byte, rest @ ..] = text` ends | and does not use its result | resolved to `expr::free` | X274, R341 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `whole` | after the loop `while let [byte, rest @ ..] = text` ends | tail | X276 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `text` | `text` is a parameter; it is used in the condition `let [byte, rest @ ..] = text`. | V135 |
| `stack` | `stack` is the result of `Vec::new()`, known only at run time; it is used in `fine && read_word(&mut stack, &word)`, in the condition `fine && stack.len() == 1`, in `stack.pop()`, in the argument `stack` of `free`. | V136 |
| `word` | `word` is the result of `Vec::new()`, known only at run time; it is used in `word.push(*byte)`, in the condition `word.len() > 0 && (is_space(*byte) \|\| rest.len() == 0)`, in `fine && read_word(&mut stack, &word)`. | V137 |
| `fine` | `fine` starts as `true`; it is used in `fine && read_word(&mut stack, &word)`, and in the condition `fine && stack.len() == 1`. | V138 |
| `byte` | `byte` is bound to `text` through the pattern `[byte, rest @ ..]`; it is used in the condition `!is_space(*byte)`, in the argument `*byte` of `push`, in the condition `word.len() > 0 && (is_space(*byte) \|\| rest.len() == 0)`. | V139 |
| `rest` | `rest` is bound to `text` through the pattern `[byte, rest @ ..]`; it is used in the condition `word.len() > 0 && (is_space(*byte) \|\| rest.len() == 0)`, and in `rest`, which is assigned to `text`. | V140 |
| `fine` | `fine` is set to `fine && read_word(&mut stack, &word)`, which reads `fine` and `stack` and `word`. | V141 |
| `word` | `word` is set to `Vec::new()`. | V142 |
| `text` | `text` is set to `rest`, which reads `rest`; `text` is in the condition of `while let [byte, rest @ ..] = text`. | V143 |
| `whole` | `whole` is bound to `if fine && stack.len() == 1 { stack.pop() } else { None }`; it is used in the returned value `whole`. | V144 |

### `parse::is_space` (`examples/exprc/cli/src/parse.rt:84`, crate `examples/exprc/cli`)

`parse::is_space` calls `matches!`, and ends with `matches!(byte, b' ' | b'\t' | b'\n' | b'\r')`. [X318, X319]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| promises | `parse::is_space` has no clause and no mark of its own: Rattle's default promise (no undefined behavior, no IO of its own) and its crate's marks apply. | no clause | M12 | `verdict` |
| may | rad2v reads `parse::is_space`'s claim as `safe`: its contract states no result, only Rattle's default promise of no undefined behavior (rule claim.safe). | rule `claim.safe` | R393 | `verdict` |
| may | rad2v reads `parse::is_space`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end). | rule `behavior.may-panic-may-not-end` | R394 | `verdict` |
| may | rad2v reads `parse::is_space`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R395 | `verdict` |
| status | Proved (crate verdict): `parse::is_space` is part of crate `examples/exprc/cli`, whose verdict build succeeded. | the build's evidence, under Proof | S41 | `verdict` |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `matches!(byte, b' ' \| b'\t' \| b'\n' \| b'\r')` | once, unguarded | and returns its result | macro | X318, R392 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `matches!(byte, b' ' \| b'\t' \| b'\n' \| b'\r')` | always | tail | X319 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `byte` | `byte` is a parameter; it is used in the returned value `matches!(byte, b' ' \| b'\t' \| b'\n' \| b'\r')`. | V157 |

### `parse::read_word` (`examples/exprc/cli/src/parse.rt:34`, crate `examples/exprc/cli`)

"Returns false if the word is unknown or lacks operands." (author's words) [A22]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| does | "Returns false if the word is unknown or lacks operands." (author's words) | `/// comment` | A22 | n/a (comment) |
| promises | `parse::read_word` has no clause and no mark of its own: Rattle's default promise (no undefined behavior, no IO of its own) and its crate's marks apply. | no clause | M7 | `verdict` |
| may | rad2v reads `parse::read_word`'s claim as `safe`: its contract states no result, only Rattle's default promise of no undefined behavior (rule claim.safe). | rule `claim.safe` | R362 | `verdict` |
| may | rad2v reads `parse::read_word`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end). | rule `behavior.may-panic-may-not-end` | R363 | `verdict` |
| may | rad2v reads `parse::read_word`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R364 | `verdict` |
| status | Proved (crate verdict): `parse::read_word` is part of crate `examples/exprc/cli`, whose verdict build succeeded. | the build's evidence, under Proof | S36 | `verdict` |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `unary_op(word)` | once, unguarded | in the condition `let Some(op) = unary_op(word)` | resolved to `parse::unary_op` | X278, R346 |
| `stack.len()` | when `let Some(op) = unary_op(word)` | in the condition `stack.len() < 1` | by type (library) | X279, R347 |
| `pop(stack)` | when `let Some(op) = unary_op(word)`, when `stack.len() < 1` is false | and binds its result to `operand` | resolved to `parse::pop` | X280, R348 |
| `stack.push(Expr::Un(op, operand))` | when `let Some(op) = unary_op(word)`, when `stack.len() < 1` is false | and does not use its result | by type (library) | X281, R349 |
| `binary_op(word)` | when `let Some(op) = unary_op(word)` is false | in the condition `let Some(op) = binary_op(word)` | resolved to `parse::binary_op` | X282, R352 |
| `stack.len()` | when `let Some(op) = unary_op(word)` is false, when `let Some(op) = binary_op(word)` | in the condition `stack.len() < 2` | by type (library) | X283, R353 |
| `pop(stack)` | when `let Some(op) = unary_op(word)` is false, when `let Some(op) = binary_op(word)`, when `stack.len() < 2` is false | and binds its result to `right` | resolved to `parse::pop` | X284, R354 |
| `pop(stack)` | when `let Some(op) = unary_op(word)` is false, when `let Some(op) = binary_op(word)`, when `stack.len() < 2` is false | and binds its result to `left` | resolved to `parse::pop` | X285, R355 |
| `stack.push(Expr::Bin(op, left, right))` | when `let Some(op) = unary_op(word)` is false, when `let Some(op) = binary_op(word)`, when `stack.len() < 2` is false | and does not use its result | by type (library) | X286, R356 |
| `number(word)` | when `let Some(op) = unary_op(word)` is false, when `let Some(op) = binary_op(word)` is false | in the condition `let Some(n) = number(word)` | resolved to `parse::number` | X287, R359 |
| `stack.push(Expr::Const(n))` | when `let Some(op) = unary_op(word)` is false, when `let Some(op) = binary_op(word)` is false, when `let Some(n) = number(word)` | and does not use its result | by type (library) | X288, R360 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `false` | when `let Some(op) = unary_op(word)`, when `stack.len() < 1` | return | X289 |
| `false` | when `let Some(op) = unary_op(word)` is false, when `let Some(op) = binary_op(word)`, when `stack.len() < 2` | return | X290 |
| `false` | when `let Some(op) = unary_op(word)` is false, when `let Some(op) = binary_op(word)` is false, when `let Some(n) = number(word)` is false | return | X291 |
| `true` | if none of the returns above happened | tail | X292, X289, X290, X291 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `stack` | `stack` is a parameter; it is used in the condition `stack.len() < 1`, in the argument `stack` of `pop`, in `stack.push(Expr::Un(op, operand))`, in the condition `stack.len() < 2`, and 2 more place(s). | V145 |
| `word` | `word` is a parameter; it is used in the condition `let Some(op) = unary_op(word)`, in the condition `let Some(op) = binary_op(word)`, in the condition `let Some(n) = number(word)`. | V146 |
| `op` | `op` is bound to `unary_op(word)` through the pattern `Some(op)`; it is used in the argument `Expr::Un(op, operand)` of `push`. | V147 |
| `operand` | `operand` is the result of `pop(stack)`, known only at run time; it is used in the argument `Expr::Un(op, operand)` of `push`. | V148 |
| `op` | `op` is bound to `binary_op(word)` through the pattern `Some(op)`; it is used in the argument `Expr::Bin(op, left, right)` of `push`. | V149 |
| `right` | `right` is the result of `pop(stack)`, known only at run time; it is used in the argument `Expr::Bin(op, left, right)` of `push`. | V150 |
| `left` | `left` is the result of `pop(stack)`, known only at run time; it is used in the argument `Expr::Bin(op, left, right)` of `push`. | V151 |
| `n` | `n` is bound to `number(word)` through the pattern `Some(n)`; it is used in the argument `Expr::Const(n)` of `push`. | V152 |

### `parse::unary_op` (`examples/exprc/cli/src/parse.rt:60`, crate `examples/exprc/cli`)

`parse::unary_op` calls nothing, and ends with `Some(UnOp::Neg)` or `Some(UnOp::Not)` or `None`. [X299, X300, X301]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| promises | `parse::unary_op` has no clause and no mark of its own: Rattle's default promise (no undefined behavior, no IO of its own) and its crate's marks apply. | no clause | M9 | `verdict` |
| may | rad2v reads `parse::unary_op`'s claim as `safe`: its contract states no result, only Rattle's default promise of no undefined behavior (rule claim.safe). | rule `claim.safe` | R373 | `verdict` |
| may | rad2v reads `parse::unary_op`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end). | rule `behavior.may-panic-may-not-end` | R374 | `verdict` |
| may | rad2v reads `parse::unary_op`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R375 | `verdict` |
| status | Proved (crate verdict): `parse::unary_op` is part of crate `examples/exprc/cli`, whose verdict build succeeded. | the build's evidence, under Proof | S38 | `verdict` |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `Some(UnOp::Neg)` | on arm `b"neg"` of `match word` | tail | X299 |
| `Some(UnOp::Not)` | on arm `b"not"` of `match word` | tail | X300 |
| `None` | on arm `_` of `match word` | tail | X301 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `word` | `word` is a parameter; it is used as the scrutinee `word`. | V154 |

### `parse::pop` (`examples/exprc/cli/src/parse.rt:56`, crate `examples/exprc/cli`)

`parse::pop` calls `pop`, `unwrap`, `Box::new`, and ends with `Box::new(stack.pop().unwrap())`. [X294, X295, X296, X297]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| promises | `parse::pop` has no clause and no mark of its own: Rattle's default promise (no undefined behavior, no IO of its own) and its crate's marks apply. | no clause | M8 | `verdict` |
| may | rad2v reads `parse::pop`'s claim as `safe`: its contract states no result, only Rattle's default promise of no undefined behavior (rule claim.safe). | rule `claim.safe` | R368 | `verdict` |
| may | rad2v reads `parse::pop`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end). | rule `behavior.may-panic-may-not-end` | R369 | `verdict` |
| may | rad2v reads `parse::pop`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R370 | `verdict` |
| status | Proved (crate verdict): `parse::pop` is part of crate `examples/exprc/cli`, whose verdict build succeeded. | the build's evidence, under Proof | S37 | `verdict` |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `stack.pop()` | once, unguarded | in the argument `stack.pop().unwrap()` of `Box::new` | by type (library) | X294, R366 |
| `stack.pop().unwrap()` | once, unguarded | in the argument `stack.pop().unwrap()` of `Box::new` | by type (library) | X295, R367 |
| `Box::new(stack.pop().unwrap())` | once, unguarded | and returns its result | resolved (library) | X296, R365 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `Box::new(stack.pop().unwrap())` | always | tail | X297 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `stack` | `stack` is a parameter; it is used in the argument `stack.pop().unwrap()` of `Box::new`. | V153 |

### `parse::binary_op` (`examples/exprc/cli/src/parse.rt:68`, crate `examples/exprc/cli`)

`parse::binary_op` calls nothing, and ends with `Some(BinOp::Add)` or `Some(BinOp::Sub)` or `Some(BinOp::Mul)` or `Some(BinOp::And)` (or more). [X303, X304, X305, X306, X307, X308, X309]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| promises | `parse::binary_op` has no clause and no mark of its own: Rattle's default promise (no undefined behavior, no IO of its own) and its crate's marks apply. | no clause | M10 | `verdict` |
| may | rad2v reads `parse::binary_op`'s claim as `safe`: its contract states no result, only Rattle's default promise of no undefined behavior (rule claim.safe). | rule `claim.safe` | R382 | `verdict` |
| may | rad2v reads `parse::binary_op`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end). | rule `behavior.may-panic-may-not-end` | R383 | `verdict` |
| may | rad2v reads `parse::binary_op`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R384 | `verdict` |
| status | Proved (crate verdict): `parse::binary_op` is part of crate `examples/exprc/cli`, whose verdict build succeeded. | the build's evidence, under Proof | S39 | `verdict` |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `Some(BinOp::Add)` | on arm `b"add"` of `match word` | tail | X303 |
| `Some(BinOp::Sub)` | on arm `b"sub"` of `match word` | tail | X304 |
| `Some(BinOp::Mul)` | on arm `b"mul"` of `match word` | tail | X305 |
| `Some(BinOp::And)` | on arm `b"and"` of `match word` | tail | X306 |
| `Some(BinOp::Or)` | on arm `b"or"` of `match word` | tail | X307 |
| `Some(BinOp::Xor)` | on arm `b"xor"` of `match word` | tail | X308 |
| `None` | on arm `_` of `match word` | tail | X309 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `word` | `word` is a parameter; it is used as the scrutinee `word`. | V155 |

### `parse::number` (`examples/exprc/cli/src/parse.rt:80`, crate `examples/exprc/cli`)

`parse::number` calls `str::from_utf8`, `ok`, `parse`, and ends with `str::from_utf8(word).ok()?.parse::<i64>().ok()`. [X311, X312, X313, X315, X316]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| promises | `parse::number` has no clause and no mark of its own: Rattle's default promise (no undefined behavior, no IO of its own) and its crate's marks apply. | no clause | M11 | `verdict` |
| may | rad2v reads `parse::number`'s claim as `safe`: its contract states no result, only Rattle's default promise of no undefined behavior (rule claim.safe). | rule `claim.safe` | R389 | `verdict` |
| may | rad2v reads `parse::number`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end). | rule `behavior.may-panic-may-not-end` | R390 | `verdict` |
| may | rad2v reads `parse::number`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R391 | `verdict` |
| status | Proved (crate verdict): `parse::number` is part of crate `examples/exprc/cli`, whose verdict build succeeded. | the build's evidence, under Proof | S40 | `verdict` |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `str::from_utf8(word)` | once, unguarded | and calls `.ok` on its result in `str::from_utf8(word).ok()?.parse::<i64>().ok()` | resolved (library) | X311, R385 |
| `str::from_utf8(word).ok()` | once, unguarded | `?` ends `parse::number` with its error | ambiguous: 1 candidate, listed in the `.rad2v` | X312, R386 |
| `str::from_utf8(word).ok()?.parse::<i64>()` | once, unguarded | and calls `.ok` on its result in `str::from_utf8(word).ok()?.parse::<i64>().ok()` | ambiguous: 1 candidate, listed in the `.rad2v` | X313, R387 |
| `str::from_utf8(word).ok()?.parse::<i64>().ok()` | once, unguarded | and returns its result | ambiguous: 1 candidate, listed in the `.rad2v` | X314, R388 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| the error of 'str::from_utf8(word).ok()' | always | try | X315 |
| `str::from_utf8(word).ok()?.parse::<i64>().ok()` | if the `?` exit above did not happen | tail | X316, X315 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `word` | `word` is a parameter; it is used in `str::from_utf8(word).ok()?.parse::<i64>().ok()`. | V156 |

### `write_all` (`examples/exprc/cli/src/main.rt:53`, crate `examples/exprc/cli`)

"A write may take only some of the bytes." (author's words) [A21]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| does | "A write may take only some of the bytes." (author's words) | `/// comment` | A21 | n/a (comment) |
| does | `write_all` repeats `while bytes.len() > 0`; it leaves the loop when `bytes.len() > 0` is false, or by 1 `?`. | `while bytes.len() > 0` | X258 | n/a (code) |
| does | The contract of the library's `io::write` says, after each system call: `specs.io.Own (specs.io.Writes file bytes.now io.old) io.log`, with `file` = `file`. | `io::write(file, bytes)` and the callee's clause | X257, X262, C55 | n/a (code) |
| may | `write_all` is marked `#[unconfined]`: it may exit and do any IO. | `#[unconfined]` | M5 | `verdict` |
| may | rad2v reads `write_all`'s claim as `safe`: its contract states no result, only Rattle's default promise of no undefined behavior (rule claim.safe). | rule `claim.safe` | R327 | `verdict` |
| may | rad2v reads `write_all`'s behavior as `may-panic-may-not-end`: it may panic, and it may run forever (rule behavior.may-panic-may-not-end). | rule `behavior.may-panic-may-not-end` | R328 | `verdict` |
| may | rad2v reads `write_all`'s IO as unconfined: it may exit and do any IO (rule io.unconfined). | rule `io.unconfined` | R329 | `verdict` |
| status | Proved (crate verdict): `write_all` is part of crate `examples/exprc/cli`, whose verdict build succeeded. | the build's evidence, under Proof | S34 | `verdict` |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `bytes.len()` | once, unguarded | in the condition `bytes.len() > 0` | by type (library) | X256, R324 |
| `io::write(file, bytes)` | in each iteration of `while bytes.len() > 0` | `?` ends `write_all` with its error | resolved (library) | X257, R325 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| the error of 'io::write(file, bytes)' | in each iteration of `while bytes.len() > 0` | try | X259 |
| `Ok(())` | if the `?` exit above did not happen, and after the loop `while bytes.len() > 0` ends | tail | X260, X259 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `file` | `file` is a parameter; it is used in the argument `file` of `io::write`. | V131 |
| `bytes` | `bytes` is a parameter; it is used in the condition `bytes.len() > 0`, in the argument `bytes` of `io::write`, in `&bytes[written..]`, which is assigned to `bytes`. | V132 |
| `written` | `written` is the result of `io::write(file, bytes)?`, known only at run time; it is used in `&bytes[written..]`, which is assigned to `bytes`. | V133 |
| `bytes` | `bytes` is set to `&bytes[written..]`, which reads `bytes` and `written`; `bytes` is in the condition of `while bytes.len() > 0`. | V134 |

</details>

<details>
<summary><code>exprc</code>: 31 functions</summary>

### `assembler::assemble` (`examples/exprc/src/assembler.rt:102`, crate `examples/exprc`)

`assembler::assemble` calls `Vec::new`, `encode`, and ends with `code`. [X1, X2, X4]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| does | `assembler::assemble` repeats `while let [first, rest @ ..] = instrs`; it leaves the loop when `instrs` does not match `[first, rest @ ..]`. | `while let [first, rest @ ..] = instrs` | X3 | n/a (code) |
| may | Crate `examples/exprc` is marked `#![total]`: by default its functions don't panic, and they end. | `#![total]` | M1 | `verdict` |
| may | rad2v reads `assembler::assemble`'s claim as `functional`: its contract states a result (rule claim.functional). | rule `claim.functional` | R3 | `verdict` |
| may | rad2v reads `assembler::assemble`'s behavior as `total`: it never panics, and it ends (rule behavior.total). | rule `behavior.total` | R4 | `verdict` |
| may | rad2v reads `assembler::assemble`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R5 | `verdict` |
| status | Proved (crate verdict): `assembler::assemble` is part of crate `examples/exprc`, whose verdict build succeeded. | the build's evidence, under Proof | S1 | `verdict` |

**Needs and guarantees**

| Plain words | Original clause | Definitions | Ids |
|---|---|---|---|
| When it returns: `model.EncodesAll result instrs.now` (original). | `ensures { model.EncodesAll result instrs.now }` | `EncodesAll` [D1] | C1, D1 |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `Vec::new()` | once, unguarded | and binds its result to `mut code` | resolved (library) | X1, R1 |
| `encode(&mut code, *first)` | in each iteration of `while let [first, rest @ ..] = instrs` | and does not use its result | resolved to `assembler::encode` | X2, R2 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `code` | after the loop `while let [first, rest @ ..] = instrs` ends | tail | X4 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `instrs` | `instrs` is a parameter; it is used in the condition `let [first, rest @ ..] = instrs`. | V1 |
| `code` | `code` is the result of `Vec::new()`, known only at run time; it is used in the argument `&mut code` of `encode`, and in the returned value `code`. | V2 |
| `first` | `first` is bound to `instrs` through the pattern `[first, rest @ ..]`; it is used in the argument `*first` of `encode`. | V3 |
| `rest` | `rest` is bound to `instrs` through the pattern `[first, rest @ ..]`; it is used in `rest`, which is assigned to `instrs`. | V4 |
| `instrs` | `instrs` is set to `rest`, which reads `rest`; `instrs` is in the condition of `while let [first, rest @ ..] = instrs`. | V5 |

### `assembler::encode` (`examples/exprc/src/assembler.rt:113`, crate `examples/exprc`)

`assembler::encode` calls `number`, `mod_rm`, `extend_from_slice`, `encode_mov_imm`, `encode_alu`, 2 more, and ends with `code.extend_from_slice(&[ REX_W, 0x89, mod_rm(number(src), number(dst)), ])` or `encode_mov_imm(code, dst, bits)` or `code.extend_from_slice(&[REX_W, 0xF7, mod_rm(3, number(r))])` or `code.extend_from_slice(&[REX_W, 0xF7, mod_rm(2, number(r))])` (or more). [X6, X8, X9, X10, X17, X30, X33, X35, X36, X37, X38, X39, X40, X41, X42, X43, X44, X45, X46]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| may | Crate `examples/exprc` is marked `#![total]`: by default its functions don't panic, and they end. | `#![total]` | M1 | `verdict` |
| may | rad2v reads `assembler::encode`'s claim as `functional`: its contract states a result (rule claim.functional). | rule `claim.functional` | R46 | `verdict` |
| may | rad2v reads `assembler::encode`'s behavior as `total`: it never panics, and it ends (rule behavior.total). | rule `behavior.total` | R47 | `verdict` |
| may | rad2v reads `assembler::encode`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R48 | `verdict` |
| status | Proved (crate verdict): `assembler::encode` is part of crate `examples/exprc`, whose verdict build succeeded. | the build's evidence, under Proof | S2 | `verdict` |

**Needs and guarantees**

| Plain words | Original clause | Definitions | Ids |
|---|---|---|---|
| When it returns: for some `bytes` of `List ℕ`, `code.new` is `code.old ++ bytes`, and `model.Encodes bytes instr` holds. (template) | `ensures { (bytes : List ℕ) × (code.new ≡ code.old ++ bytes) × model.Encodes bytes instr }` | `Encodes` [D2] | C2, D2 |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `number(src)` | on arm `Instr::Mov(dst, src)` of `match instr` | in the argument `&[ REX_W, 0x89, mod_rm(number(src), number(dst)), ]` of `extend_from_slice` | resolved to `assembler::number` | X6, R9 |
| `number(dst)` | on arm `Instr::Mov(dst, src)` of `match instr` | in the argument `&[ REX_W, 0x89, mod_rm(number(src), number(dst)), ]` of `extend_from_slice` | resolved to `assembler::number` | X7, R10 |
| `mod_rm(number(src), number(dst))` | on arm `Instr::Mov(dst, src)` of `match instr` | in the argument `&[ REX_W, 0x89, mod_rm(number(src), number(dst)), ]` of `extend_from_slice` | resolved to `assembler::mod_rm` | X8, R8 |
| `code.extend_from_slice(&[ REX_W, 0x89, mod_rm(number(src), number(dst)), ])` | on arm `Instr::Mov(dst, src)` of `match instr` | and returns its result | by type (library) | X9, R7 |
| `encode_mov_imm(code, dst, bits)` | on arm `Instr::MovImm(dst, bits)` of `match instr` | and returns its result | resolved to `assembler::encode_mov_imm` | X10, R12 |
| `number(r)` | on arm `Instr::Neg(r)` of `match instr` | in the argument `&[REX_W, 0xF7, mod_rm(3, number(r))]` of `extend_from_slice` | resolved to `assembler::number` | X11, R16 |
| `mod_rm(3, number(r))` | on arm `Instr::Neg(r)` of `match instr` | in the argument `&[REX_W, 0xF7, mod_rm(3, number(r))]` of `extend_from_slice` | resolved to `assembler::mod_rm` | X12, R15 |
| `code.extend_from_slice(&[REX_W, 0xF7, mod_rm(3, number(r))])` | on arm `Instr::Neg(r)` of `match instr` | and returns its result | by type (library) | X13, R14 |
| `number(r)` | on arm `Instr::Not(r)` of `match instr` | in the argument `&[REX_W, 0xF7, mod_rm(2, number(r))]` of `extend_from_slice` | resolved to `assembler::number` | X14, R20 |
| `mod_rm(2, number(r))` | on arm `Instr::Not(r)` of `match instr` | in the argument `&[REX_W, 0xF7, mod_rm(2, number(r))]` of `extend_from_slice` | resolved to `assembler::mod_rm` | X15, R19 |
| `code.extend_from_slice(&[REX_W, 0xF7, mod_rm(2, number(r))])` | on arm `Instr::Not(r)` of `match instr` | and returns its result | by type (library) | X16, R18 |
| `encode_alu(code, op, dst, src)` | on arm `Instr::Alu(op, dst, src)` of `match instr` | and returns its result | resolved to `assembler::encode_alu` | X17, R22 |
| `number(dst)` | on arm `Instr::Imul(dst, src)` of `match instr` | in the argument `&[ REX_W, 0x0F, 0xAF, mod_rm(number(dst), number(src)), ]` of `extend_from_slice` | resolved to `assembler::number` | X18, R26 |
| `number(src)` | on arm `Instr::Imul(dst, src)` of `match instr` | in the argument `&[ REX_W, 0x0F, 0xAF, mod_rm(number(dst), number(src)), ]` of `extend_from_slice` | resolved to `assembler::number` | X19, R27 |
| `mod_rm(number(dst), number(src))` | on arm `Instr::Imul(dst, src)` of `match instr` | in the argument `&[ REX_W, 0x0F, 0xAF, mod_rm(number(dst), number(src)), ]` of `extend_from_slice` | resolved to `assembler::mod_rm` | X20, R25 |
| `code.extend_from_slice(&[ REX_W, 0x0F, 0xAF, mod_rm(number(dst), number(src)), ])` | on arm `Instr::Imul(dst, src)` of `match instr` | and returns its result | by type (library) | X21, R24 |
| `number(r)` | on arm `Instr::Div(r)` of `match instr` | in the argument `&[REX_W, 0xF7, mod_rm(6, number(r))]` of `extend_from_slice` | resolved to `assembler::number` | X22, R31 |
| `mod_rm(6, number(r))` | on arm `Instr::Div(r)` of `match instr` | in the argument `&[REX_W, 0xF7, mod_rm(6, number(r))]` of `extend_from_slice` | resolved to `assembler::mod_rm` | X23, R30 |
| `code.extend_from_slice(&[REX_W, 0xF7, mod_rm(6, number(r))])` | on arm `Instr::Div(r)` of `match instr` | and returns its result | by type (library) | X24, R29 |
| `number(r)` | on arm `Instr::Test(r)` of `match instr` | in the argument `&[REX_W, 0x85, mod_rm(number(r), number(r))]` of `extend_from_slice` | resolved to `assembler::number` | X25, R35 |
| `number(r)` | on arm `Instr::Test(r)` of `match instr` | in the argument `&[REX_W, 0x85, mod_rm(number(r), number(r))]` of `extend_from_slice` | resolved to `assembler::number` | X26, R36 |
| `mod_rm(number(r), number(r))` | on arm `Instr::Test(r)` of `match instr` | in the argument `&[REX_W, 0x85, mod_rm(number(r), number(r))]` of `extend_from_slice` | resolved to `assembler::mod_rm` | X27, R34 |
| `code.extend_from_slice(&[REX_W, 0x85, mod_rm(number(r), number(r))])` | on arm `Instr::Test(r)` of `match instr` | and returns its result | by type (library) | X28, R33 |
| `number(r)` | on arm `Instr::Push(r)` of `match instr` | in the argument `0x50 + number(r)` of `push` | resolved to `assembler::number` | X29, R39 |
| `code.push(0x50 + number(r))` | on arm `Instr::Push(r)` of `match instr` | and returns its result | by type (library) | X30, R38 |
| `number(r)` | on arm `Instr::Pop(r)` of `match instr` | in the argument `0x58 + number(r)` of `push` | resolved to `assembler::number` | X31, R42 |
| `code.push(0x58 + number(r))` | on arm `Instr::Pop(r)` of `match instr` | and returns its result | by type (library) | X32, R41 |
| `encode_jump(code, cond, offset)` | on arm `Instr::JumpIf(cond, offset)` of `match instr` | and returns its result | resolved to `assembler::encode_jump` | X33, R44 |
| `code.extend_from_slice(&[0x0F, 0x05])` | on arm `Instr::Syscall` of `match instr` | and returns its result | by type (library) | X34, R45 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `code.extend_from_slice(&[ REX_W, 0x89, mod_rm(number(src), number(dst)), ])` | on arm `Instr::Mov(dst, src)` of `match instr` | tail | X35 |
| `encode_mov_imm(code, dst, bits)` | on arm `Instr::MovImm(dst, bits)` of `match instr` | tail | X36 |
| `code.extend_from_slice(&[REX_W, 0xF7, mod_rm(3, number(r))])` | on arm `Instr::Neg(r)` of `match instr` | tail | X37 |
| `code.extend_from_slice(&[REX_W, 0xF7, mod_rm(2, number(r))])` | on arm `Instr::Not(r)` of `match instr` | tail | X38 |
| `encode_alu(code, op, dst, src)` | on arm `Instr::Alu(op, dst, src)` of `match instr` | tail | X39 |
| `code.extend_from_slice(&[ REX_W, 0x0F, 0xAF, mod_rm(number(dst), number(src)), ])` | on arm `Instr::Imul(dst, src)` of `match instr` | tail | X40 |
| `code.extend_from_slice(&[REX_W, 0xF7, mod_rm(6, number(r))])` | on arm `Instr::Div(r)` of `match instr` | tail | X41 |
| `code.extend_from_slice(&[REX_W, 0x85, mod_rm(number(r), number(r))])` | on arm `Instr::Test(r)` of `match instr` | tail | X42 |
| `code.push(0x50 + number(r))` | on arm `Instr::Push(r)` of `match instr` | tail | X43 |
| `code.push(0x58 + number(r))` | on arm `Instr::Pop(r)` of `match instr` | tail | X44 |
| `encode_jump(code, cond, offset)` | on arm `Instr::JumpIf(cond, offset)` of `match instr` | tail | X45 |
| `code.extend_from_slice(&[0x0F, 0x05])` | on arm `Instr::Syscall` of `match instr` | tail | X46 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `code` | `code` is a parameter; it is used in `code.extend_from_slice(&[ REX_W, 0x89, mod_rm(number(src), number(dst)), ])`, in the argument `code` of `encode_mov_imm`, in `code.extend_from_slice(&[REX_W, 0xF7, mod_rm(3, number(r))])`, in `code.extend_from_slice(&[REX_W, 0xF7, mod_rm(2, number(r))])`, and 8 more place(s). | V7 |
| `instr` | `instr` is a parameter; it is used as the scrutinee `instr`. | V8 |
| `dst` | `dst` is bound to `instr` through the pattern `Instr::Mov(dst, src)`; it is used in the argument `&[ REX_W, 0x89, mod_rm(number(src), number(dst)), ]` of `extend_from_slice`. | V9 |
| `src` | `src` is bound to `instr` through the pattern `Instr::Mov(dst, src)`; it is used in the argument `&[ REX_W, 0x89, mod_rm(number(src), number(dst)), ]` of `extend_from_slice`. | V10 |
| `dst` | `dst` is bound to `instr` through the pattern `Instr::MovImm(dst, bits)`; it is used in the argument `dst` of `encode_mov_imm`. | V11 |
| `bits` | `bits` is bound to `instr` through the pattern `Instr::MovImm(dst, bits)`; it is used in the argument `bits` of `encode_mov_imm`. | V12 |
| `r` | `r` is bound to `instr` through the pattern `Instr::Neg(r)`; it is used in the argument `&[REX_W, 0xF7, mod_rm(3, number(r))]` of `extend_from_slice`. | V13 |
| `r` | `r` is bound to `instr` through the pattern `Instr::Not(r)`; it is used in the argument `&[REX_W, 0xF7, mod_rm(2, number(r))]` of `extend_from_slice`. | V14 |
| `op` | `op` is bound to `instr` through the pattern `Instr::Alu(op, dst, src)`; it is used in the argument `op` of `encode_alu`. | V15 |
| `dst` | `dst` is bound to `instr` through the pattern `Instr::Alu(op, dst, src)`; it is used in the argument `dst` of `encode_alu`. | V16 |
| `src` | `src` is bound to `instr` through the pattern `Instr::Alu(op, dst, src)`; it is used in the argument `src` of `encode_alu`. | V17 |
| `dst` | `dst` is bound to `instr` through the pattern `Instr::Imul(dst, src)`; it is used in the argument `&[ REX_W, 0x0F, 0xAF, mod_rm(number(dst), number(src)), ]` of `extend_from_slice`. | V18 |
| `src` | `src` is bound to `instr` through the pattern `Instr::Imul(dst, src)`; it is used in the argument `&[ REX_W, 0x0F, 0xAF, mod_rm(number(dst), number(src)), ]` of `extend_from_slice`. | V19 |
| `r` | `r` is bound to `instr` through the pattern `Instr::Div(r)`; it is used in the argument `&[REX_W, 0xF7, mod_rm(6, number(r))]` of `extend_from_slice`. | V20 |
| `r` | `r` is bound to `instr` through the pattern `Instr::Test(r)`; it is used in the argument `&[REX_W, 0x85, mod_rm(number(r), number(r))]` of `extend_from_slice`. | V21 |
| `r` | `r` is bound to `instr` through the pattern `Instr::Push(r)`; it is used in the argument `0x50 + number(r)` of `push`. | V22 |
| `r` | `r` is bound to `instr` through the pattern `Instr::Pop(r)`; it is used in the argument `0x58 + number(r)` of `push`. | V23 |
| `cond` | `cond` is bound to `instr` through the pattern `Instr::JumpIf(cond, offset)`; it is used in the argument `cond` of `encode_jump`. | V24 |
| `offset` | `offset` is bound to `instr` through the pattern `Instr::JumpIf(cond, offset)`; it is used in the argument `offset` of `encode_jump`. | V25 |
| `REX_W` | `REX_W` is `0x48` (`examples/exprc/src/assembler.rt:98`). | V6 |

### `assembler::number` (`examples/exprc/src/assembler.rt:194`, crate `examples/exprc`)

`assembler::number` calls nothing, and ends with `r as u8`. [X72]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| may | Crate `examples/exprc` is marked `#![total]`: by default its functions don't panic, and they end. | `#![total]` | M1 | `verdict` |
| may | rad2v reads `assembler::number`'s claim as `functional`: its contract states a result (rule claim.functional). | rule `claim.functional` | R76 | `verdict` |
| may | rad2v reads `assembler::number`'s behavior as `total`: it never panics, and it ends (rule behavior.total). | rule `behavior.total` | R77 | `verdict` |
| may | rad2v reads `assembler::number`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R78 | `verdict` |
| status | Proved (crate verdict): `assembler::number` is part of crate `examples/exprc`, whose verdict build succeeded. | the build's evidence, under Proof | S7 | `verdict` |

**Needs and guarantees**

| Plain words | Original clause | Definitions | Ids |
|---|---|---|---|
| When it returns: the result is `model.Gpr-number r`, and `result` is less than `8`. (template) | `ensures { (result ≡ model.Gpr-number r) × (result < 8) }` | none | C8, D6 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `r as u8` | always | tail | X72 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `r` | `r` is a parameter; it is used in the returned value `r as u8`. | V39 |

### `assembler::mod_rm` (`examples/exprc/src/assembler.rt:187`, crate `examples/exprc`)

"The byte that names a register, and either another register or more of the opcode." (author's words) [A11]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| does | "The byte that names a register, and either another register or more of the opcode." (author's words) | `/// comment` | A11 | n/a (comment) |
| may | Crate `examples/exprc` is marked `#![total]`: by default its functions don't panic, and they end. | `#![total]` | M1 | `verdict` |
| may | rad2v reads `assembler::mod_rm`'s claim as `functional`: its contract states a result (rule claim.functional). | rule `claim.functional` | R73 | `verdict` |
| may | rad2v reads `assembler::mod_rm`'s behavior as `total`: it never panics, and it ends (rule behavior.total). | rule `behavior.total` | R74 | `verdict` |
| may | rad2v reads `assembler::mod_rm`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R75 | `verdict` |
| status | Proved (crate verdict): `assembler::mod_rm` is part of crate `examples/exprc`, whose verdict build succeeded. | the build's evidence, under Proof | S6 | `verdict` |

**Needs and guarantees**

| Plain words | Original clause | Definitions | Ids |
|---|---|---|---|
| It needs: `reg` is less than `8`, and `rm` is less than `8`. (template) | `requires { (reg < 8) × (rm < 8) }` | none | C6 |
| When it returns: the result is `0xC0 + 8 * reg + rm`. (template) | `ensures { result ≡ 0xC0 + 8 * reg + rm }` | none | C7 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `0xC0 + 8 * reg + rm` | always | tail | X70 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `reg` | `reg` is a parameter; it is used in `0xC0 + 8 * reg + rm`. | V37 |
| `rm` | `rm` is a parameter; it is used in `0xC0 + 8 * reg + rm`. | V38 |

### `assembler::encode_mov_imm` (`examples/exprc/src/assembler.rt:142`, crate `examples/exprc`)

"Uses the four-byte form if the number fits in an `i32`." (author's words) [A10]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| does | "Uses the four-byte form if the number fits in an `i32`." (author's words) | `/// comment` | A10 | n/a (comment) |
| may | Crate `examples/exprc` is marked `#![total]`: by default its functions don't panic, and they end. | `#![total]` | M1 | `verdict` |
| may | rad2v reads `assembler::encode_mov_imm`'s claim as `functional`: its contract states a result (rule claim.functional). | rule `claim.functional` | R56 | `verdict` |
| may | rad2v reads `assembler::encode_mov_imm`'s behavior as `total`: it never panics, and it ends (rule behavior.total). | rule `behavior.total` | R57 | `verdict` |
| may | rad2v reads `assembler::encode_mov_imm`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R58 | `verdict` |
| status | Proved (crate verdict): `assembler::encode_mov_imm` is part of crate `examples/exprc`, whose verdict build succeeded. | the build's evidence, under Proof | S3 | `verdict` |

**Needs and guarantees**

| Plain words | Original clause | Definitions | Ids |
|---|---|---|---|
| When it returns: for some `bytes` of `List ℕ`, `code.new` is `code.old ++ bytes`, and `model.Encodes bytes (model.mov_imm dst bits)` holds. (template) | `ensures { (bytes : List ℕ) × (code.new ≡ code.old ++ bytes) × model.Encodes bytes (model.mov_imm dst bits) }` | `Encodes` [D2], `mov_imm` [D3] | C3, D2, D3 |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `number(dst)` | when `bits < 0x8000_0000 \|\| 0xFFFF_FFFF_8000_0000 <= bits` | in the argument `&[REX_W, 0xC7, mod_rm(0, number(dst))]` of `extend_from_slice` | resolved to `assembler::number` | X48, R51 |
| `mod_rm(0, number(dst))` | when `bits < 0x8000_0000 \|\| 0xFFFF_FFFF_8000_0000 <= bits` | in the argument `&[REX_W, 0xC7, mod_rm(0, number(dst))]` of `extend_from_slice` | resolved to `assembler::mod_rm` | X49, R50 |
| `code.extend_from_slice(&[REX_W, 0xC7, mod_rm(0, number(dst))])` | when `bits < 0x8000_0000 \|\| 0xFFFF_FFFF_8000_0000 <= bits` | and does not use its result | by type (library) | X50, R49 |
| `little_endian(code, 4, bits)` | when `bits < 0x8000_0000 \|\| 0xFFFF_FFFF_8000_0000 <= bits` | and does not use its result | resolved to `assembler::little_endian` | X51, R52 |
| `number(dst)` | when `bits < 0x8000_0000 \|\| 0xFFFF_FFFF_8000_0000 <= bits` is false | in the argument `&[REX_W, 0xB8 + number(dst)]` of `extend_from_slice` | resolved to `assembler::number` | X52, R54 |
| `code.extend_from_slice(&[REX_W, 0xB8 + number(dst)])` | when `bits < 0x8000_0000 \|\| 0xFFFF_FFFF_8000_0000 <= bits` is false | and does not use its result | by type (library) | X53, R53 |
| `little_endian(code, 8, bits)` | when `bits < 0x8000_0000 \|\| 0xFFFF_FFFF_8000_0000 <= bits` is false | and does not use its result | resolved to `assembler::little_endian` | X54, R55 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `()` | when `bits < 0x8000_0000 \|\| 0xFFFF_FFFF_8000_0000 <= bits` | tail | X55 |
| `()` | when `bits < 0x8000_0000 \|\| 0xFFFF_FFFF_8000_0000 <= bits` is false | tail | X56 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `code` | `code` is a parameter; it is used in `code.extend_from_slice(&[REX_W, 0xC7, mod_rm(0, number(dst))])`, in the argument `code` of `little_endian`, in `code.extend_from_slice(&[REX_W, 0xB8 + number(dst)])`. | V26 |
| `dst` | `dst` is a parameter; it is used in the argument `&[REX_W, 0xC7, mod_rm(0, number(dst))]` of `extend_from_slice`, and in the argument `&[REX_W, 0xB8 + number(dst)]` of `extend_from_slice`. | V27 |
| `bits` | `bits` is a parameter; it is used in the condition `bits < 0x8000_0000 \|\| 0xFFFF_FFFF_8000_0000 <= bits`, and in the argument `bits` of `little_endian`. | V28 |
| `REX_W` | `REX_W` is `0x48` (`examples/exprc/src/assembler.rt:98`). | V6 |

### `assembler::little_endian` (`examples/exprc/src/assembler.rt:200`, crate `examples/exprc`)

`assembler::little_endian` calls `push`, and ends with `()`. [X74, X76]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| does | `assembler::little_endian` repeats `while width > 0`; it leaves the loop when `width > 0` is false. | `while width > 0` | X75 | n/a (code) |
| may | Crate `examples/exprc` is marked `#![total]`: by default its functions don't panic, and they end. | `#![total]` | M1 | `verdict` |
| may | rad2v reads `assembler::little_endian`'s claim as `functional`: its contract states a result (rule claim.functional). | rule `claim.functional` | R80 | `verdict` |
| may | rad2v reads `assembler::little_endian`'s behavior as `total`: it never panics, and it ends (rule behavior.total). | rule `behavior.total` | R81 | `verdict` |
| may | rad2v reads `assembler::little_endian`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R82 | `verdict` |
| status | Proved (crate verdict): `assembler::little_endian` is part of crate `examples/exprc`, whose verdict build succeeded. | the build's evidence, under Proof | S8 | `verdict` |

**Needs and guarantees**

| Plain words | Original clause | Definitions | Ids |
|---|---|---|---|
| When it returns: for some `bytes` of `List ℕ`, `out.new` is `out.old ++ bytes`, and `as_bytes bytes` is `model.bytes_of width value`. (template) | `ensures { (bytes : List ℕ) × (out.new ≡ out.old ++ bytes) × (as_bytes bytes ≡ model.bytes_of width value) }` | `as_bytes` [D7], `bytes_of` [D8] | C9, D7, D8 |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `out.push((value % 256) as u8)` | in each iteration of `while width > 0` | and does not use its result | by type (library) | X74, R79 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `()` | after the loop `while width > 0` ends | tail | X76 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `out` | `out` is a parameter; it is used in `out.push((value % 256) as u8)`. | V40 |
| `width` | `width` is a parameter; it is used in the condition `width > 0`. | V41 |
| `value` | `value` is a parameter; it is used in the argument `(value % 256) as u8` of `push`. | V42 |
| `value` | `value` is set to `value / 256`. | V43 |
| `width` | `width` is set to `width - 1`; `width` is in the condition of `while width > 0`. | V44 |

### `assembler::encode_alu` (`examples/exprc/src/assembler.rt:157`, crate `examples/exprc`)

`assembler::encode_alu` calls `number`, `mod_rm`, `extend_from_slice`, and ends with `()`. [X58, X60, X61, X62]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| may | Crate `examples/exprc` is marked `#![total]`: by default its functions don't panic, and they end. | `#![total]` | M1 | `verdict` |
| may | rad2v reads `assembler::encode_alu`'s claim as `functional`: its contract states a result (rule claim.functional). | rule `claim.functional` | R63 | `verdict` |
| may | rad2v reads `assembler::encode_alu`'s behavior as `total`: it never panics, and it ends (rule behavior.total). | rule `behavior.total` | R64 | `verdict` |
| may | rad2v reads `assembler::encode_alu`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R65 | `verdict` |
| status | Proved (crate verdict): `assembler::encode_alu` is part of crate `examples/exprc`, whose verdict build succeeded. | the build's evidence, under Proof | S4 | `verdict` |

**Needs and guarantees**

| Plain words | Original clause | Definitions | Ids |
|---|---|---|---|
| When it returns: for some `bytes` of `List ℕ`, `code.new` is `code.old ++ bytes`, and `model.Encodes bytes (model.alu op dst src)` holds. (template) | `ensures { (bytes : List ℕ) × (code.new ≡ code.old ++ bytes) × model.Encodes bytes (model.alu op dst src) }` | `Encodes` [D2], `alu` [D4] | C4, D2, D4 |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `number(src)` | once, unguarded | in the argument `&[REX_W, opcode, mod_rm(number(src), number(dst))]` of `extend_from_slice` | resolved to `assembler::number` | X58, R61 |
| `number(dst)` | once, unguarded | in the argument `&[REX_W, opcode, mod_rm(number(src), number(dst))]` of `extend_from_slice` | resolved to `assembler::number` | X59, R62 |
| `mod_rm(number(src), number(dst))` | once, unguarded | in the argument `&[REX_W, opcode, mod_rm(number(src), number(dst))]` of `extend_from_slice` | resolved to `assembler::mod_rm` | X60, R60 |
| `code.extend_from_slice(&[REX_W, opcode, mod_rm(number(src), number(dst))])` | once, unguarded | and does not use its result | by type (library) | X61, R59 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `()` | always | tail | X62 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `code` | `code` is a parameter; it is used in `code.extend_from_slice(&[REX_W, opcode, mod_rm(number(src), number(dst))])`. | V29 |
| `op` | `op` is a parameter; it is used as the scrutinee `op`. | V30 |
| `dst` | `dst` is a parameter; it is used in the argument `&[REX_W, opcode, mod_rm(number(src), number(dst))]` of `extend_from_slice`. | V31 |
| `src` | `src` is a parameter; it is used in the argument `&[REX_W, opcode, mod_rm(number(src), number(dst))]` of `extend_from_slice`. | V32 |
| `opcode` | `opcode` is bound to `match op { AluOp::Add => 0x01, AluOp::Sub => 0x29, AluOp::And => 0x21, AluOp::Or => 0x09, AluOp::Xor => 0x31, }`; it is used in the argument `&[REX_W, opcode, mod_rm(number(src), number(dst))]` of `extend_from_slice`. | V33 |
| `REX_W` | `REX_W` is `0x48` (`examples/exprc/src/assembler.rt:98`). | V6 |

### `assembler::encode_jump` (`examples/exprc/src/assembler.rt:173`, crate `examples/exprc`)

`assembler::encode_jump` calls `push`, `cast_unsigned`, `little_endian`, and ends with `()`. [X64, X66, X67, X68]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| may | Crate `examples/exprc` is marked `#![total]`: by default its functions don't panic, and they end. | `#![total]` | M1 | `verdict` |
| may | rad2v reads `assembler::encode_jump`'s claim as `functional`: its contract states a result (rule claim.functional). | rule `claim.functional` | R70 | `verdict` |
| may | rad2v reads `assembler::encode_jump`'s behavior as `total`: it never panics, and it ends (rule behavior.total). | rule `behavior.total` | R71 | `verdict` |
| may | rad2v reads `assembler::encode_jump`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R72 | `verdict` |
| status | Proved (crate verdict): `assembler::encode_jump` is part of crate `examples/exprc`, whose verdict build succeeded. | the build's evidence, under Proof | S5 | `verdict` |

**Needs and guarantees**

| Plain words | Original clause | Definitions | Ids |
|---|---|---|---|
| When it returns: for some `bytes` of `List ℕ`, `code.new` is `code.old ++ bytes`, and `model.Encodes bytes (model.jump_if cond offset)` holds. (template) | `ensures { (bytes : List ℕ) × (code.new ≡ code.old ++ bytes) × model.Encodes bytes (model.jump_if cond offset) }` | `Encodes` [D2], `jump_if` [D5] | C5, D2, D5 |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `code.push(0x75)` | on arm `Cond::NotEqual` of `match cond` | — | by type (library) | X64, R66 |
| `code.push(0x79)` | on arm `Cond::NonNegative` of `match cond` | — | by type (library) | X65, R67 |
| `(offset as i64).cast_unsigned()` | once, unguarded | in the argument `(offset as i64).cast_unsigned()` of `little_endian` | by type (library) | X66, R69 |
| `little_endian(code, 1, (offset as i64).cast_unsigned())` | once, unguarded | and does not use its result | resolved to `assembler::little_endian` | X67, R68 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `()` | always | tail | X68 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `code` | `code` is a parameter; it is used in `code.push(0x75)`, in `code.push(0x79)`, in the argument `code` of `little_endian`. | V34 |
| `cond` | `cond` is a parameter; it is used as the scrutinee `cond`. | V35 |
| `offset` | `offset` is a parameter; it is used in the argument `(offset as i64).cast_unsigned()` of `little_endian`. | V36 |

### `compile` (`examples/exprc/src/lib.rt:33`, crate `examples/exprc`)

`compile` calls `evaluate`, `link`, and ends with `link(&evaluate(expr))`. [X174, X175, X176]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| may | Crate `examples/exprc` is marked `#![total]`: by default its functions don't panic, and they end. | `#![total]` | M1 | `verdict` |
| may | rad2v reads `compile`'s claim as `functional`: its contract states a result (rule claim.functional). | rule `claim.functional` | R207 | `verdict` |
| may | rad2v reads `compile`'s behavior as `total`: it never panics, and it ends (rule behavior.total). | rule `behavior.total` | R208 | `verdict` |
| may | rad2v reads `compile`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R209 | `verdict` |
| status | Proved (crate verdict): `compile` is part of crate `examples/exprc`, whose verdict build succeeded. | the build's evidence, under Proof | S21 | `verdict` |

**Needs and guarantees**

| Plain words | Original clause | Definitions | Ids |
|---|---|---|---|
| When it returns: for every `host` of `Host`, every `launch` of `Launch`, if `Ready host launch` holds, then `Correct x86Isa host Allocator.any Scope-alone writes_succeed (file result) launch λ _ trace status. Wrote (twin.interpret expr) trace × (status ≡ exited 0)` holds (`Prints` unfolded once). | `ensures { Prints result (twin.interpret expr) }` | `Prints` [D24], `interpret` [D23] | C24, D24, D23 |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `evaluate(expr)` | once, unguarded | in the argument `&evaluate(expr)` of `link` | resolved to `evaluate::evaluate` | X174, R206 |
| `link(&evaluate(expr))` | once, unguarded | and returns its result | resolved to `link::link` | X175, R205 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `link(&evaluate(expr))` | always | tail | X176 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `expr` | `expr` is a parameter; it is used in the argument `&evaluate(expr)` of `link`. | V101 |

### `evaluate::evaluate` (`examples/exprc/src/evaluate.rt:16`, crate `examples/exprc`)

`evaluate::evaluate` calls `Vec::new`, `vec!`, `pop`, `visit`, `encode`, 1 more, and ends with `code`. [X102, X103, X104, X105, X106, X107, X109]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| does | `evaluate::evaluate` repeats `while let Some(task) = tasks.pop()`; it leaves the loop when `tasks.pop()` does not match `Some(task)`. | `while let Some(task) = tasks.pop()` | X108 | n/a (code) |
| may | Crate `examples/exprc` is marked `#![total]`: by default its functions don't panic, and they end. | `#![total]` | M1 | `verdict` |
| may | rad2v reads `evaluate::evaluate`'s claim as `functional`: its contract states a result (rule claim.functional). | rule `claim.functional` | R119 | `verdict` |
| may | rad2v reads `evaluate::evaluate`'s behavior as `total`: it never panics, and it ends (rule behavior.total). | rule `behavior.total` | R120 | `verdict` |
| may | rad2v reads `evaluate::evaluate`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R121 | `verdict` |
| status | Proved (crate verdict): `evaluate::evaluate` is part of crate `examples/exprc`, whose verdict build succeeded. | the build's evidence, under Proof | S12 | `verdict` |

**Needs and guarantees**

| Plain words | Original clause | Definitions | Ids |
|---|---|---|---|
| When it returns: "It needs at most a word of stack for each of its bytes." (author's words, on `Computes`). | `ensures { Computes result (twin.eval expr) }` | `Computes` [D12], `eval` [D13] | C15, A14, D12, D13 |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `Vec::new()` | once, unguarded | and binds its result to `mut code` | resolved (library) | X102, R109 |
| `vec![Task::Visit(expr)]` | once, unguarded | and binds its result to `mut tasks` | macro | X103, R110 |
| `tasks.pop()` | once, unguarded | in the condition `let Some(task) = tasks.pop()` | by type (library) | X104, R113 |
| `visit(&mut tasks, part)` | in each iteration of `while let Some(task) = tasks.pop()`, on arm `Task::Visit(part)` of `match task` | — | resolved to `evaluate::visit` | X105, R115 |
| `encode(&mut code, instr)` | in each iteration of `while let Some(task) = tasks.pop()`, on arm `Task::Emit(instr)` of `match task` | — | resolved to `assembler::encode` | X106, R117 |
| `tasks.destroy_empty()` | after the loop `while let Some(task) = tasks.pop()` ends | and does not use its result | by type (library) | X107, R118 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `code` | after the loop `while let Some(task) = tasks.pop()` ends | tail | X109 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `expr` | `expr` is a parameter; it is used in the argument `expr` of `Task::Visit`. | V69 |
| `code` | `code` is the result of `Vec::new()`, known only at run time; it is used in the argument `&mut code` of `encode`, and in the returned value `code`. | V70 |
| `tasks` | `tasks` is the result of `vec![Task::Visit(expr)]`, known only at run time; it is used in the condition `let Some(task) = tasks.pop()`, in the argument `&mut tasks` of `visit`, in `tasks.destroy_empty()`. | V71 |
| `task` | `task` is bound to `tasks.pop()` through the pattern `Some(task)`; it is used as the scrutinee `task`. | V72 |
| `part` | `part` is bound to `task` through the pattern `Task::Visit(part)`; it is used in the argument `part` of `visit`. | V73 |
| `instr` | `instr` is bound to `task` through the pattern `Task::Emit(instr)`; it is used in the argument `instr` of `encode`. | V74 |

### `evaluate::visit` (`examples/exprc/src/evaluate.rt:37`, crate `examples/exprc`)

"The last task runs first. A right operand waits on the stack while the left one is computed." (author's words) [A15]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| does | "The last task runs first. A right operand waits on the stack while the left one is computed." (author's words) | `/// comment` | A15 | n/a (comment) |
| may | Crate `examples/exprc` is marked `#![total]`: by default its functions don't panic, and they end. | `#![total]` | M1 | `verdict` |
| may | rad2v reads `evaluate::visit`'s claim as `functional`: its contract states a result (rule claim.functional). | rule `claim.functional` | R147 | `verdict` |
| may | rad2v reads `evaluate::visit`'s behavior as `total`: it never panics, and it ends (rule behavior.total). | rule `behavior.total` | R148 | `verdict` |
| may | rad2v reads `evaluate::visit`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R149 | `verdict` |
| status | Proved (crate verdict): `evaluate::visit` is part of crate `examples/exprc`, whose verdict build succeeded. | the build's evidence, under Proof | S13 | `verdict` |

**Needs and guarantees**

| Plain words | Original clause | Definitions | Ids |
|---|---|---|---|
| When it returns (`suffices`): for every `code` of `List ℕ`, if `DoesAll code tasks.new` holds, then `DoesAll code (tasks.old ++ [ types.Visit expr ])` holds. (template) | `ensures { (code : List ℕ) → DoesAll code tasks.new → DoesAll code (tasks.old ++ [ types.Visit expr ]) }` | `DoesAll` [D14] | C16, D14 |
| When it returns (`shrinks`): `turns tasks.new` is less than `turns tasks.old + 4 * nodes expr`. (template) | `ensures { turns tasks.new < turns tasks.old + 4 * nodes expr }` | `nodes` [D15], `turns` [D16] | C17, D15, D16 |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `n.cast_unsigned()` | on arm `Expr::Const(n)` of `match expr` | in the argument `Task::Emit(MovImm(Rax, n.cast_unsigned()))` of `push` | ambiguous: 16 candidates, listed in the `.rad2v` | X111, R126 |
| `tasks.push(Task::Emit(MovImm(Rax, n.cast_unsigned())))` | on arm `Expr::Const(n)` of `match expr` | and returns its result | by type (library) | X112, R123 |
| `unary(op)` | on arm `Expr::Un(op, operand)` of `match expr` | in the argument `Task::Emit(unary(op))` of `push` | resolved to `evaluate::unary` | X113, R130 |
| `tasks.push(Task::Emit(unary(op)))` | on arm `Expr::Un(op, operand)` of `match expr` | and does not use its result | by type (library) | X114, R128 |
| `tasks.push(Task::Visit(*operand))` | on arm `Expr::Un(op, operand)` of `match expr` | and does not use its result | by type (library) | X115, R131 |
| `binary(op)` | on arm `Expr::Bin(op, left, right)` of `match expr` | in the argument `Task::Emit(binary(op))` of `push` | resolved to `evaluate::binary` | X116, R136 |
| `tasks.push(Task::Emit(binary(op)))` | on arm `Expr::Bin(op, left, right)` of `match expr` | and does not use its result | by type (library) | X117, R134 |
| `tasks.push(Task::Emit(Pop(Rcx)))` | on arm `Expr::Bin(op, left, right)` of `match expr` | and does not use its result | by type (library) | X118, R137 |
| `tasks.push(Task::Visit(*left))` | on arm `Expr::Bin(op, left, right)` of `match expr` | and does not use its result | by type (library) | X119, R140 |
| `tasks.push(Task::Emit(Push(Rax)))` | on arm `Expr::Bin(op, left, right)` of `match expr` | and does not use its result | by type (library) | X120, R142 |
| `tasks.push(Task::Visit(*right))` | on arm `Expr::Bin(op, left, right)` of `match expr` | and does not use its result | by type (library) | X121, R145 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `tasks.push(Task::Emit(MovImm(Rax, n.cast_unsigned())))` | on arm `Expr::Const(n)` of `match expr` | tail | X122 |
| `()` | on arm `Expr::Un(op, operand)` of `match expr` | tail | X123 |
| `()` | on arm `Expr::Bin(op, left, right)` of `match expr` | tail | X124 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `tasks` | `tasks` is a parameter; it is used in `tasks.push(Task::Emit(MovImm(Rax, n.cast_unsigned())))`, in `tasks.push(Task::Emit(unary(op)))`, in `tasks.push(Task::Visit(*operand))`, in `tasks.push(Task::Emit(binary(op)))`, and 4 more place(s). | V75 |
| `expr` | `expr` is a parameter; it is used as the scrutinee `expr`. | V76 |
| `n` | `n` is bound to `expr` through the pattern `Expr::Const(n)`; it is used in the argument `Task::Emit(MovImm(Rax, n.cast_unsigned()))` of `push`. | V77 |
| `op` | `op` is bound to `expr` through the pattern `Expr::Un(op, operand)`; it is used in the argument `Task::Emit(unary(op))` of `push`. | V78 |
| `operand` | `operand` is bound to `expr` through the pattern `Expr::Un(op, operand)`; it is used in the argument `Task::Visit(*operand)` of `push`. | V79 |
| `op` | `op` is bound to `expr` through the pattern `Expr::Bin(op, left, right)`; it is used in the argument `Task::Emit(binary(op))` of `push`. | V80 |
| `left` | `left` is bound to `expr` through the pattern `Expr::Bin(op, left, right)`; it is used in the argument `Task::Visit(*left)` of `push`. | V81 |
| `right` | `right` is bound to `expr` through the pattern `Expr::Bin(op, left, right)`; it is used in the argument `Task::Visit(*right)` of `push`. | V82 |

### `evaluate::unary` (`examples/exprc/src/evaluate.rt:61`, crate `examples/exprc`)

`evaluate::unary` calls nothing, and ends with `Neg(Rax)` or `Not(Rax)`. [X126, X127]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| may | Crate `examples/exprc` is marked `#![total]`: by default its functions don't panic, and they end. | `#![total]` | M1 | `verdict` |
| may | rad2v reads `evaluate::unary`'s claim as `functional`: its contract states a result (rule claim.functional). | rule `claim.functional` | R152 | `verdict` |
| may | rad2v reads `evaluate::unary`'s behavior as `total`: it never panics, and it ends (rule behavior.total). | rule `behavior.total` | R153 | `verdict` |
| may | rad2v reads `evaluate::unary`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R154 | `verdict` |
| status | Proved (crate verdict): `evaluate::unary` is part of crate `examples/exprc`, whose verdict build succeeded. | the build's evidence, under Proof | S14 | `verdict` |

**Needs and guarantees**

| Plain words | Original clause | Definitions | Ids |
|---|---|---|---|
| When it returns: for every `code` of `List ℕ`, if `Encodes code result` holds, then `SetsRax code 0 λ before. twin.UnOp-eval op (rax before)` holds. (template) | `ensures { (code : List ℕ) → Encodes code result → SetsRax code 0 λ before. twin.UnOp-eval op (rax before) }` | `Encodes` [D2], `SetsRax` [D17], `rax` [D18], `UnOp-eval` [D19] | C18, D2, D17, D18, D19 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `Neg(Rax)` | on arm `UnOp::Neg` of `match op` | tail | X126 |
| `Not(Rax)` | on arm `UnOp::Not` of `match op` | tail | X127 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `op` | `op` is a parameter; it is used as the scrutinee `op`. | V83 |

### `evaluate::binary` (`examples/exprc/src/evaluate.rt:74`, crate `examples/exprc`)

`evaluate::binary` calls nothing, and ends with `Alu(AluOp::Add, Rax, Rcx)` or `Alu(AluOp::Sub, Rax, Rcx)` or `Imul(Rax, Rcx)` or `Alu(AluOp::And, Rax, Rcx)` (or more). [X129, X130, X131, X132, X133, X134]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| may | Crate `examples/exprc` is marked `#![total]`: by default its functions don't panic, and they end. | `#![total]` | M1 | `verdict` |
| may | rad2v reads `evaluate::binary`'s claim as `functional`: its contract states a result (rule claim.functional). | rule `claim.functional` | R161 | `verdict` |
| may | rad2v reads `evaluate::binary`'s behavior as `total`: it never panics, and it ends (rule behavior.total). | rule `behavior.total` | R162 | `verdict` |
| may | rad2v reads `evaluate::binary`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R163 | `verdict` |
| status | Proved (crate verdict): `evaluate::binary` is part of crate `examples/exprc`, whose verdict build succeeded. | the build's evidence, under Proof | S15 | `verdict` |

**Needs and guarantees**

| Plain words | Original clause | Definitions | Ids |
|---|---|---|---|
| When it returns: for every `code` of `List ℕ`, if `Encodes code result` holds, then `SetsRax code 0 λ before. twin.BinOp-eval op (rax before) (rcx before)` holds. (template) | `ensures { (code : List ℕ) → Encodes code result → SetsRax code 0 λ before. twin.BinOp-eval op (rax before) (rcx before) }` | `Encodes` [D2], `SetsRax` [D17], `rax` [D18], `rcx` [D20], `BinOp-eval` [D21] | C19, D2, D17, D18, D20, D21 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `Alu(AluOp::Add, Rax, Rcx)` | on arm `BinOp::Add` of `match op` | tail | X129 |
| `Alu(AluOp::Sub, Rax, Rcx)` | on arm `BinOp::Sub` of `match op` | tail | X130 |
| `Imul(Rax, Rcx)` | on arm `BinOp::Mul` of `match op` | tail | X131 |
| `Alu(AluOp::And, Rax, Rcx)` | on arm `BinOp::And` of `match op` | tail | X132 |
| `Alu(AluOp::Or, Rax, Rcx)` | on arm `BinOp::Or` of `match op` | tail | X133 |
| `Alu(AluOp::Xor, Rax, Rcx)` | on arm `BinOp::Xor` of `match op` | tail | X134 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `op` | `op` is a parameter; it is used as the scrutinee `op`. | V84 |

### `link::link` (`examples/exprc/src/link.rt:24`, crate `examples/exprc`)

`link::link` calls `assemble`, `extend_from_slice`, `print`, `exit`, `elf`, and ends with `elf(&code)`. [X178, X179, X180, X182, X184, X185]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| may | Crate `examples/exprc` is marked `#![total]`: by default its functions don't panic, and they end. | `#![total]` | M1 | `verdict` |
| may | rad2v reads `link::link`'s claim as `functional`: its contract states a result (rule claim.functional). | rule `claim.functional` | R218 | `verdict` |
| may | rad2v reads `link::link`'s behavior as `total`: it never panics, and it ends (rule behavior.total). | rule `behavior.total` | R219 | `verdict` |
| may | rad2v reads `link::link`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R220 | `verdict` |
| status | Proved (crate verdict): `link::link` is part of crate `examples/exprc`, whose verdict build succeeded. | the build's evidence, under Proof | S22 | `verdict` |

**Needs and guarantees**

| Plain words | Original clause | Definitions | Ids |
|---|---|---|---|
| When it returns: for every `value` of `U64`, if `Computes body.now value` holds, then `Prints result (line value)` holds. (template) | `ensures { (value : U64) → Computes body.now value → Prints result (line value) }` | `Computes` [D12], `Prints` [D24], `line` [D26], `value` [D27] | C25, D12, D24, D25, D26, D27 |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `assemble(&[MovImm(Rsp, STACK_TOP)])` | once, unguarded | and binds its result to `mut code` | resolved to `assembler::assemble` | X178, R210 |
| `code.extend_from_slice(body)` | once, unguarded | and does not use its result | by type (library) | X179, R212 |
| `print()` | once, unguarded | in the argument `&print()` of `extend_from_slice` | resolved to `link::print` | X180, R214 |
| `code.extend_from_slice(&print())` | once, unguarded | and does not use its result | by type (library) | X181, R213 |
| `exit(0)` | once, unguarded | in the argument `&exit(0)` of `extend_from_slice` | resolved to `link::exit` | X182, R216 |
| `code.extend_from_slice(&exit(0))` | once, unguarded | and does not use its result | by type (library) | X183, R215 |
| `elf(&code)` | once, unguarded | and returns its result | resolved to `elf::elf` | X184, R217 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `elf(&code)` | always | tail | X185 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `body` | `body` is a parameter; it is used in the argument `body` of `extend_from_slice`. | V102 |
| `code` | `code` is the result of `assemble(&[MovImm(Rsp, STACK_TOP)])`, known only at run time; it is used in `code.extend_from_slice(body)`, in `code.extend_from_slice(&print())`, in `code.extend_from_slice(&exit(0))`, in the argument `&code` of `elf`. | V103 |
| `STACK_TOP` | `STACK_TOP` is `0x5555_5555_4000` (`examples/exprc/src/elf.rt:14`). | V45 |

### `link::print` (`examples/exprc/src/link.rt:36`, crate `examples/exprc`)

`link::print` calls `push_char`, `push_number`, `extend_from_slice`, `print_stack`, and ends with `code`. [X187, X188, X189, X190, X192]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| may | Crate `examples/exprc` is marked `#![total]`: by default its functions don't panic, and they end. | `#![total]` | M1 | `verdict` |
| may | rad2v reads `link::print`'s claim as `functional`: its contract states a result (rule claim.functional). | rule `claim.functional` | R226 | `verdict` |
| may | rad2v reads `link::print`'s behavior as `total`: it never panics, and it ends (rule behavior.total). | rule `behavior.total` | R227 | `verdict` |
| may | rad2v reads `link::print`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R228 | `verdict` |
| status | Proved (crate verdict): `link::print` is part of crate `examples/exprc`, whose verdict build succeeded. | the build's evidence, under Proof | S23 | `verdict` |

**Needs and guarantees**

| Plain words | Original clause | Definitions | Ids |
|---|---|---|---|
| When it returns (`runs`): "A total Hoare triple, for code in the file that needs `depth` words of stack." (author's words, on `Triple`). | `ensures { Triple (λ before. (before.stack ≡ []) × (before.trace ≡ [])) result 21 (λ before after. Wrote (line (rax before)) after.trace) }` | `Triple` [D28], `Wrote` [D29], `line` [D26], `rax` [D18] | C26, A18, D28, D29, D26, D18 |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `push_char(b'\n')` | once, unguarded | and binds its result to `mut code` | resolved to `link::push_char` | X187, R221 |
| `push_number()` | once, unguarded | in the argument `&push_number()` of `extend_from_slice` | resolved to `link::push_number` | X188, R223 |
| `code.extend_from_slice(&push_number())` | once, unguarded | and does not use its result | by type (library) | X189, R222 |
| `print_stack()` | once, unguarded | in the argument `&print_stack()` of `extend_from_slice` | resolved to `link::print_stack` | X190, R225 |
| `code.extend_from_slice(&print_stack())` | once, unguarded | and does not use its result | by type (library) | X191, R224 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `code` | always | tail | X192 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `code` | `code` is the result of `push_char(b'\n')`, known only at run time; it is used in `code.extend_from_slice(&push_number())`, in `code.extend_from_slice(&print_stack())`, in the returned value `code`. | V104 |

### `link::push_char` (`examples/exprc/src/link.rt:48`, crate `examples/exprc`)

`link::push_char` calls `assemble`, and ends with `assemble(&[MovImm(Rdx, c as u64), Push(Rdx)])`. [X194, X195]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| may | Crate `examples/exprc` is marked `#![total]`: by default its functions don't panic, and they end. | `#![total]` | M1 | `verdict` |
| may | rad2v reads `link::push_char`'s claim as `functional`: its contract states a result (rule claim.functional). | rule `claim.functional` | R232 | `verdict` |
| may | rad2v reads `link::push_char`'s behavior as `total`: it never panics, and it ends (rule behavior.total). | rule `behavior.total` | R233 | `verdict` |
| may | rad2v reads `link::push_char`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R234 | `verdict` |
| status | Proved (crate verdict): `link::push_char` is part of crate `examples/exprc`, whose verdict build succeeded. | the build's evidence, under Proof | S24 | `verdict` |

**Needs and guarantees**

| Plain words | Original clause | Definitions | Ids |
|---|---|---|---|
| When it returns (`runs`): "A total Hoare triple, for code in the file that needs `depth` words of stack." (author's words, on `Triple`). | `ensures { Triple (λ _. ⊤) result 1 λ before after. (after.stack ≡ slot c ∷ before.stack) × (rax after ≡ rax before) × (after.trace ≡ before.trace) }` | `Triple` [D28], `rax` [D18], `slot` [D22] | C27, A18, D28, D18, D22 |
| When it returns (`size`): `length result` is at most `11`. (template) | `ensures { length result ≤ 11 }` | none | C28 |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `assemble(&[MovImm(Rdx, c as u64), Push(Rdx)])` | once, unguarded | and returns its result | resolved to `assembler::assemble` | X194, R229 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `assemble(&[MovImm(Rdx, c as u64), Push(Rdx)])` | always | tail | X195 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `c` | `c` is a parameter; it is used in the argument `&[MovImm(Rdx, c as u64), Push(Rdx)]` of `assemble`. | V105 |

### `link::push_number` (`examples/exprc/src/link.rt:60`, crate `examples/exprc`)

`link::push_number` calls `assemble`, `if_negative`, `extend_from_slice`, `push_digit`, `repeat_until_zero`, 1 more, and ends with `code`. [X197, X199, X200, X201, X202, X204, X207]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| may | Crate `examples/exprc` is marked `#![total]`: by default its functions don't panic, and they end. | `#![total]` | M1 | `verdict` |
| may | rad2v reads `link::push_number`'s claim as `functional`: its contract states a result (rule claim.functional). | rule `claim.functional` | R247 | `verdict` |
| may | rad2v reads `link::push_number`'s behavior as `total`: it never panics, and it ends (rule behavior.total). | rule `behavior.total` | R248 | `verdict` |
| may | rad2v reads `link::push_number`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R249 | `verdict` |
| status | Proved (crate verdict): `link::push_number` is part of crate `examples/exprc`, whose verdict build succeeded. | the build's evidence, under Proof | S25 | `verdict` |

**Needs and guarantees**

| Plain words | Original clause | Definitions | Ids |
|---|---|---|---|
| When it returns (`runs`): "A total Hoare triple, for code in the file that needs `depth` words of stack." (author's words, on `Triple`). | `ensures { Triple (λ _. ⊤) result 20 λ before after. (after.stack ≡ slots (decimal (rax before)) ++ before.stack) × (after.trace ≡ before.trace) }` | `Triple` [D28], `decimal` [D30], `rax` [D18], `slots` [D31] | C29, A18, D28, D30, D18, D31 |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `assemble(&[Mov(Rbx, Rax)])` | once, unguarded | and binds its result to `mut code` | resolved to `assembler::assemble` | X197, R235 |
| `assemble(&[Neg(Rax)])` | once, unguarded | in the argument `&if_negative(Rbx, &assemble(&[Neg(Rax)]))` of `extend_from_slice` | resolved to `assembler::assemble` | X198, R239 |
| `if_negative(Rbx, &assemble(&[Neg(Rax)]))` | once, unguarded | in the argument `&if_negative(Rbx, &assemble(&[Neg(Rax)]))` of `extend_from_slice` | resolved to `link::if_negative` | X199, R238 |
| `code.extend_from_slice(&if_negative(Rbx, &assemble(&[Neg(Rax)])))` | once, unguarded | and does not use its result | by type (library) | X200, R237 |
| `push_digit()` | once, unguarded | in the argument `&repeat_until_zero(Rax, push_digit())` of `extend_from_slice` | resolved to `link::push_digit` | X201, R243 |
| `repeat_until_zero(Rax, push_digit())` | once, unguarded | in the argument `&repeat_until_zero(Rax, push_digit())` of `extend_from_slice` | resolved to `link::repeat_until_zero` | X202, R242 |
| `code.extend_from_slice(&repeat_until_zero(Rax, push_digit()))` | once, unguarded | and does not use its result | by type (library) | X203, R241 |
| `push_char(b'-')` | once, unguarded | in the argument `&if_negative(Rbx, &push_char(b'-'))` of `extend_from_slice` | resolved to `link::push_char` | X204, R246 |
| `if_negative(Rbx, &push_char(b'-'))` | once, unguarded | in the argument `&if_negative(Rbx, &push_char(b'-'))` of `extend_from_slice` | resolved to `link::if_negative` | X205, R245 |
| `code.extend_from_slice(&if_negative(Rbx, &push_char(b'-')))` | once, unguarded | and does not use its result | by type (library) | X206, R244 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `code` | always | tail | X207 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `code` | `code` is the result of `assemble(&[Mov(Rbx, Rax)])`, known only at run time; it is used in `code.extend_from_slice(&if_negative(Rbx, &assemble(&[Neg(Rax)])))`, in `code.extend_from_slice(&repeat_until_zero(Rax, push_digit()))`, in `code.extend_from_slice(&if_negative(Rbx, &push_char(b'-')))`, in the returned value `code`. | V106 |

### `link::if_negative` (`examples/exprc/src/link.rt:142`, crate `examples/exprc`)

`link::if_negative` calls `len`, `assemble`, `extend_from_slice`, and ends with `code`. [X227, X228, X229, X230]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| may | Crate `examples/exprc` is marked `#![total]`: by default its functions don't panic, and they end. | `#![total]` | M1 | `verdict` |
| may | rad2v reads `link::if_negative`'s claim as `functional`: its contract states a result (rule claim.functional). | rule `claim.functional` | R293 | `verdict` |
| may | rad2v reads `link::if_negative`'s behavior as `total`: it never panics, and it ends (rule behavior.total). | rule `behavior.total` | R294 | `verdict` |
| may | rad2v reads `link::if_negative`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R295 | `verdict` |
| status | Proved (crate verdict): `link::if_negative` is part of crate `examples/exprc`, whose verdict build succeeded. | the build's evidence, under Proof | S30 | `verdict` |

**Needs and guarantees**

| Plain words | Original clause | Definitions | Ids |
|---|---|---|---|
| Its `ghost` clause (`pre`): `State → Type 0` (original). | `ghost { State → Type 0 }` | `State` [D37] | C37, D37 |
| Its `ghost` clause (`depth`): `ℕ` (original). | `ghost { ℕ }` | none | C38 |
| Its `ghost` clause (`post`): `(before after : State) → Type 0` (original). | `ghost { (before after : State) → Type 0 }` | `State` [D37] | C39, D37 |
| It needs (`short`): `length body.now` is less than `128`. (template) | `requires { length body.now < 128 }` | none | C40 |
| It needs (`taken`): for every `x` of `Setting`, every `rest` of `Code`, every `before` of `State`, every `start` of `Process`, if `IsAt x start (body.now ++ rest) before.registers before.stack before.trace` holds, then if `pre before` holds, and `is_negative (value before r)` is `true`, then if `length before.stack + depth` is at most `length x.file`, then `Reaches x.setup.config writes_succeed start λ end. (after : State) × IsAt x end rest after.registers after.stack after.trace × post before after` holds (`Triple` unfolded once). | `requires { Triple (λ s. pre s × (is_negative (value s r) ≡ true)) body.now depth post }` | `Triple` [D28], `is_negative` [D38], `value` [D27] | C41, D28, D38, D27 |
| It needs (`skipped`): for every `s` of `State`, if `pre s` holds, then if `is_negative (value s r)` is `false`, then `post s s` holds. (template) | `requires { (s : State) → pre s → is_negative (value s r) ≡ false → post s s }` | `State` [D37], `is_negative` [D38], `value` [D27] | C42, D37, D38, D27 |
| When it returns (`runs`): for every `x` of `Setting`, every `rest` of `Code`, every `before` of `State`, every `start` of `Process`, if `IsAt x start (result ++ rest) before.registers before.stack before.trace` holds, then if `pre before` holds, then if `length before.stack + depth` is at most `length x.file`, then `Reaches x.setup.config writes_succeed start λ end. (after : State) × IsAt x end rest after.registers after.stack after.trace × post before after` holds (`Triple` unfolded once). | `ensures { Triple pre result depth post }` | `Triple` [D28] | C43, D28 |
| When it returns (`size`): `length result` is at most `length body.now + 6`. (template) | `ensures { length result ≤ length body.now + 6 }` | none | C44 |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `body.len()` | once, unguarded | in the argument `&[Test(r), JumpIf(Cond::NonNegative, body.len() as i8)]` of `assemble` | by type (library) | X227, R291 |
| `assemble(&[Test(r), JumpIf(Cond::NonNegative, body.len() as i8)])` | once, unguarded | and binds its result to `mut code` | resolved to `assembler::assemble` | X228, R288 |
| `code.extend_from_slice(body)` | once, unguarded | and does not use its result | by type (library) | X229, R292 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `code` | always | tail | X230 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `r` | `r` is a parameter; it is used in the argument `&[Test(r), JumpIf(Cond::NonNegative, body.len() as i8)]` of `assemble`. | V112 |
| `body` | `body` is a parameter; it is used in the argument `&[Test(r), JumpIf(Cond::NonNegative, body.len() as i8)]` of `assemble`, and in the argument `body` of `extend_from_slice`. | V113 |
| `code` | `code` is the result of `assemble(&[Test(r), JumpIf(Cond::NonNegative, body.len() as i8)])`, known only at run time; it is used in `code.extend_from_slice(body)`, and in the returned value `code`. | V114 |

### `link::push_digit` (`examples/exprc/src/link.rt:74`, crate `examples/exprc`)

`link::push_digit` calls `assemble`, and ends with `assemble(&[ MovImm(Rdx, 0), MovImm(Rcx, 10), Div(Rcx), MovImm(Rcx, b'0' as u64), Alu(AluOp::Add, Rdx, Rcx), Push(Rdx), ])`. [X209, X210]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| may | Crate `examples/exprc` is marked `#![total]`: by default its functions don't panic, and they end. | `#![total]` | M1 | `verdict` |
| may | rad2v reads `link::push_digit`'s claim as `functional`: its contract states a result (rule claim.functional). | rule `claim.functional` | R257 | `verdict` |
| may | rad2v reads `link::push_digit`'s behavior as `total`: it never panics, and it ends (rule behavior.total). | rule `behavior.total` | R258 | `verdict` |
| may | rad2v reads `link::push_digit`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R259 | `verdict` |
| status | Proved (crate verdict): `link::push_digit` is part of crate `examples/exprc`, whose verdict build succeeded. | the build's evidence, under Proof | S26 | `verdict` |

**Needs and guarantees**

| Plain words | Original clause | Definitions | Ids |
|---|---|---|---|
| When it returns (`runs`): "A total Hoare triple, for code in the file that needs `depth` words of stack." (author's words, on `Triple`). | `ensures { Triple (λ _. ⊤) result 1 λ before after. let n = unsigned (rax before) in (after.stack ≡ slot (digit (n % 10)) ∷ before.stack) × (rax after ≡ slot (n / 10)) × (rbx after ≡ rbx before) × (after.trace ≡ before.trace) }` | `Triple` [D28], `digit` [D32], `rax` [D18], `rbx` [D33], `slot` [D22], `unsigned` [D34] | C30, A18, D28, D32, D18, D33, D22, D34 |
| When it returns (`size`): `length result` is at most `39`. (template) | `ensures { length result ≤ 39 }` | none | C31 |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `assemble(&[ MovImm(Rdx, 0), MovImm(Rcx, 10), Div(Rcx), MovImm(Rcx, b'0' as u64), Alu(AluOp::Add, Rdx, Rcx), Push(Rdx), ])` | once, unguarded | and returns its result | resolved to `assembler::assemble` | X209, R250 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `assemble(&[ MovImm(Rdx, 0), MovImm(Rcx, 10), Div(Rcx), MovImm(Rcx, b'0' as u64), Alu(AluOp::Add, Rdx, Rcx), Push(Rdx), ])` | always | tail | X210 |

### `link::repeat_until_zero` (`examples/exprc/src/link.rt:166`, crate `examples/exprc`)

"One turn needs `need` words of stack, and the whole loop needs `depth`." (author's words) [A20]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| does | "One turn needs `need` words of stack, and the whole loop needs `depth`." (author's words) | `/// comment` | A20 | n/a (comment) |
| may | Crate `examples/exprc` is marked `#![total]`: by default its functions don't panic, and they end. | `#![total]` | M1 | `verdict` |
| may | rad2v reads `link::repeat_until_zero`'s claim as `functional`: its contract states a result (rule claim.functional). | rule `claim.functional` | R301 | `verdict` |
| may | rad2v reads `link::repeat_until_zero`'s behavior as `total`: it never panics, and it ends (rule behavior.total). | rule `behavior.total` | R302 | `verdict` |
| may | rad2v reads `link::repeat_until_zero`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R303 | `verdict` |
| status | Proved (crate verdict): `link::repeat_until_zero` is part of crate `examples/exprc`, whose verdict build succeeded. | the build's evidence, under Proof | S31 | `verdict` |

**Needs and guarantees**

| Plain words | Original clause | Definitions | Ids |
|---|---|---|---|
| Its `ghost` clause (`invariant`): `(start now : State) → Type 0` (original). | `ghost { (start now : State) → Type 0 }` | `State` [D37] | C45, D37 |
| Its `ghost` clause (`measure`): `State → ℕ` (original). | `ghost { State → ℕ }` | `State` [D37] | C46, D37 |
| Its `ghost` clause (`need`): `ℕ` (original). | `ghost { ℕ }` | none | C47 |
| Its `ghost` clause (`depth`): `ℕ` (original). | `ghost { ℕ }` | none | C48 |
| Its `ghost` clause (`post`): `(start end : State) → Type 0` (original). | `ghost { (start end : State) → Type 0 }` | `State` [D37] | C49, D37 |
| It needs (`short`): `length body + 6` is less than `128`. (template) | `requires { length body + 6 < 128 }` | none | C50 |
| It needs (`turn`): for every `start` of `State`, `Triple (invariant start) body need (λ before after. let left = unsigned (value after r) in (0 < left → invariant start after × (measure after < measure before)) × (left ≡ 0 → post start after))` holds. (template) | `requires { (start : State) → Triple (invariant start) body need (λ before after. let left = unsigned (value after r) in (0 < left → invariant start after × (measure after < measure before)) × (left ≡ 0 → post start after)) }` | `State` [D37], `Triple` [D28], `unsigned` [D34], `value` [D27] | C51, D37, D28, D34, D27 |
| It needs (`room`): for every `start`, `now` of `State`, if `invariant start now` holds, then `length now.stack + need` is at most `length start.stack + depth`. (template) | `requires { (start now : State) → invariant start now → length now.stack + need ≤ length start.stack + depth }` | `State` [D37] | C52, D37 |
| When it returns (`runs`): for every `x` of `Setting`, every `rest` of `Code`, every `before` of `State`, every `start` of `Process`, if `IsAt x start (result ++ rest) before.registers before.stack before.trace` holds, then if `invariant before before` holds, then if `length before.stack + depth` is at most `length x.file`, then `Reaches x.setup.config writes_succeed start λ end. (after : State) × IsAt x end rest after.registers after.stack after.trace × post before after` holds (`Triple` unfolded once). | `ensures { Triple (λ s. invariant s s) result depth post }` | `Triple` [D28] | C53, D28 |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `encode(&mut body, Test(r))` | once, unguarded | and does not use its result | resolved to `assembler::encode` | X232, R296 |
| `body.len()` | once, unguarded | as an operand of `body.len() as i8 + JUMP_SIZE` | by type (library) | X233, R298 |
| `encode(&mut body, JumpIf(Cond::NotEqual, -distance))` | once, unguarded | and does not use its result | resolved to `assembler::encode` | X234, R299 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `body` | always | tail | X235 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `r` | `r` is a parameter; it is used in the argument `Test(r)` of `encode`. | V116 |
| `body` | `body` is a parameter; it is used in the argument `&mut body` of `encode`, in `body.len()`, in the returned value `body`. | V117 |
| `distance` | `distance` is bound to `body.len() as i8 + JUMP_SIZE`; it is used in the argument `JumpIf(Cond::NotEqual, -distance)` of `encode`. | V118 |
| `JUMP_SIZE` | `JUMP_SIZE` is `2` (`examples/exprc/src/assembler.rt:100`). | V115 |

### `link::print_stack` (`examples/exprc/src/link.rt:95`, crate `examples/exprc`)

`link::print_stack` calls `print_and_pop`, `repeat_until_zero`, and ends with `repeat_until_zero(Rax, print_and_pop())`. [X212, X213, X214]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| may | Crate `examples/exprc` is marked `#![total]`: by default its functions don't panic, and they end. | `#![total]` | M1 | `verdict` |
| may | rad2v reads `link::print_stack`'s claim as `functional`: its contract states a result (rule claim.functional). | rule `claim.functional` | R262 | `verdict` |
| may | rad2v reads `link::print_stack`'s behavior as `total`: it never panics, and it ends (rule behavior.total). | rule `behavior.total` | R263 | `verdict` |
| may | rad2v reads `link::print_stack`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R264 | `verdict` |
| status | Proved (crate verdict): `link::print_stack` is part of crate `examples/exprc`, whose verdict build succeeded. | the build's evidence, under Proof | S27 | `verdict` |

**Needs and guarantees**

| Plain words | Original clause | Definitions | Ids |
|---|---|---|---|
| When it returns (`runs`): "A total Hoare triple, for code in the file that needs `depth` words of stack." (author's words, on `Triple`). | `ensures { Triple (λ before. (before.stack ≢ []) × (before.trace ≡ [])) result 0 (λ before after. Wrote (low_bytes before.stack) after.trace) }` | `Triple` [D28], `Wrote` [D29], `low_bytes` [D35] | C32, A18, D28, D29, D35 |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `print_and_pop()` | once, unguarded | in the argument `print_and_pop()` of `repeat_until_zero` | resolved to `link::print_and_pop` | X212, R261 |
| `repeat_until_zero(Rax, print_and_pop())` | once, unguarded | and returns its result | resolved to `link::repeat_until_zero` | X213, R260 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `repeat_until_zero(Rax, print_and_pop())` | always | tail | X214 |

### `link::print_and_pop` (`examples/exprc/src/link.rt:105`, crate `examples/exprc`)

"It exits with 1 if the write returns less than its count, which is still in `rdx`." (author's words) [A19]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| does | "It exits with 1 if the write returns less than its count, which is still in `rdx`." (author's words) | `/// comment` | A19 | n/a (comment) |
| may | Crate `examples/exprc` is marked `#![total]`: by default its functions don't panic, and they end. | `#![total]` | M1 | `verdict` |
| may | rad2v reads `link::print_and_pop`'s claim as `functional`: its contract states a result (rule claim.functional). | rule `claim.functional` | R279 | `verdict` |
| may | rad2v reads `link::print_and_pop`'s behavior as `total`: it never panics, and it ends (rule behavior.total). | rule `behavior.total` | R280 | `verdict` |
| may | rad2v reads `link::print_and_pop`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R281 | `verdict` |
| status | Proved (crate verdict): `link::print_and_pop` is part of crate `examples/exprc`, whose verdict build succeeded. | the build's evidence, under Proof | S28 | `verdict` |

**Needs and guarantees**

| Plain words | Original clause | Definitions | Ids |
|---|---|---|---|
| When it returns (`runs`): for every `done` of `List ℕ`, `Triple (λ before. (before.stack ≢ []) × Wrote done before.trace) result 0 (λ before after. Wrote (done ++ low_bytes (take 1 before.stack)) after.trace × (after.stack ≡ drop 1 before.stack) × (unsigned (rax after) ≡ 8 * length after.stack))` holds. (template) | `ensures { (done : List ℕ) → Triple (λ before. (before.stack ≢ []) × Wrote done before.trace) result 0 (λ before after. Wrote (done ++ low_bytes (take 1 before.stack)) after.trace × (after.stack ≡ drop 1 before.stack) × (unsigned (rax after) ≡ 8 * length after.stack)) }` | `Triple` [D28], `Wrote` [D29], `low_bytes` [D35], `rax` [D18], `unsigned` [D34] | C33, D28, D29, D35, D18, D34 |
| When it returns (`size`): `length result` is at most `93`. (template) | `ensures { length result ≤ 93 }` | none | C34 |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `assemble(&[ MovImm(Rax, WRITE), MovImm(Rdi, OUTPUT), Mov(Rsi, Rsp), MovImm(Rdx, 1), Syscall, Alu(AluOp::Sub, Rax, Rdx), ])` | once, unguarded | and binds its result to `mut code` | resolved to `assembler::assemble` | X216, R265 |
| `exit(1)` | once, unguarded | in the argument `&if_negative(Rax, &exit(1))` of `extend_from_slice` | resolved to `link::exit` | X217, R273 |
| `if_negative(Rax, &exit(1))` | once, unguarded | in the argument `&if_negative(Rax, &exit(1))` of `extend_from_slice` | resolved to `link::if_negative` | X218, R272 |
| `code.extend_from_slice(&if_negative(Rax, &exit(1)))` | once, unguarded | and does not use its result | by type (library) | X219, R271 |
| `assemble(&[ Pop(Rcx), MovImm(Rax, STACK_TOP), Alu(AluOp::Sub, Rax, Rsp), ])` | once, unguarded | in the argument `&assemble(&[ Pop(Rcx), MovImm(Rax, STACK_TOP), Alu(AluOp::Sub, Rax, Rsp), ])` of `extend_from_slice` | resolved to `assembler::assemble` | X220, R275 |
| `code.extend_from_slice(&assemble(&[ Pop(Rcx), MovImm(Rax, STACK_TOP), Alu(AluOp::Sub, Rax, Rsp), ]))` | once, unguarded | and does not use its result | by type (library) | X221, R274 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `code` | always | tail | X222 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `code` | `code` is the result of `assemble(&[ MovImm(Rax, WRITE), MovImm(Rdi, OUTPUT), Mov(Rsi, Rsp), MovImm(Rdx, 1), Syscall, Alu(AluOp::Sub, Rax, Rdx), ])`, known only at run time; it is used in `code.extend_from_slice(&if_negative(Rax, &exit(1)))`, in `code.extend_from_slice(&assemble(&[ Pop(Rcx), MovImm(Rax, STACK_TOP), Alu(AluOp::Sub, Rax, Rsp), ]))`, in the returned value `code`. | V109 |
| `WRITE` | `WRITE` is `1` (`examples/exprc/src/link.rt:20`). | V107 |
| `OUTPUT` | `OUTPUT` is `1` (`examples/exprc/src/link.rt:22`). | V108 |
| `STACK_TOP` | `STACK_TOP` is `0x5555_5555_4000` (`examples/exprc/src/elf.rt:14`). | V45 |

### `link::exit` (`examples/exprc/src/link.rt:133`, crate `examples/exprc`)

`link::exit` calls `assemble`, and ends with `assemble(&[MovImm(Rax, EXIT_GROUP), MovImm(Rdi, status), Syscall])`. [X224, X225]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| may | Crate `examples/exprc` is marked `#![total]`: by default its functions don't panic, and they end. | `#![total]` | M1 | `verdict` |
| may | rad2v reads `link::exit`'s claim as `functional`: its contract states a result (rule claim.functional). | rule `claim.functional` | R285 | `verdict` |
| may | rad2v reads `link::exit`'s behavior as `total`: it never panics, and it ends (rule behavior.total). | rule `behavior.total` | R286 | `verdict` |
| may | rad2v reads `link::exit`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R287 | `verdict` |
| status | Proved (crate verdict): `link::exit` is part of crate `examples/exprc`, whose verdict build succeeded. | the build's evidence, under Proof | S29 | `verdict` |

**Needs and guarantees**

| Plain words | Original clause | Definitions | Ids |
|---|---|---|---|
| When it returns (`runs`): for every `x` of `Setting`, every `rest` of `Code`, every `before` of `State`, every `start` of `Process`, if `IsAt x start (result ++ rest) before.registers before.stack before.trace` holds, then `Total x86Isa x.setup.config linux writes_succeed start λ _ trace ended. (trace ≡ before.trace) × (ended ≡ exited status)` holds (`Exits` unfolded once). | `ensures { Exits result status }` | `Exits` [D36] | C35, D36 |
| When it returns (`size`): `length result` is at most `24`. (template) | `ensures { length result ≤ 24 }` | none | C36 |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `assemble(&[MovImm(Rax, EXIT_GROUP), MovImm(Rdi, status), Syscall])` | once, unguarded | and returns its result | resolved to `assembler::assemble` | X224, R282 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `assemble(&[MovImm(Rax, EXIT_GROUP), MovImm(Rdi, status), Syscall])` | always | tail | X225 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `status` | `status` is a parameter; it is used in the argument `&[MovImm(Rax, EXIT_GROUP), MovImm(Rdi, status), Syscall]` of `assemble`. | V111 |
| `EXIT_GROUP` | `EXIT_GROUP` is `231` (`examples/exprc/src/link.rt:21`). | V110 |

### `elf::elf` (`examples/exprc/src/elf.rt:29`, crate `examples/exprc`)

"A file that doesn't end below its stack counts as running out of memory." (author's words) [A12]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| does | "A file that doesn't end below its stack counts as running out of memory." (author's words) | `/// comment` | A12 | n/a (comment) |
| may | Crate `examples/exprc` is marked `#![total]`: by default its functions don't panic, and they end. | `#![total]` | M1 | `verdict` |
| may | rad2v reads `elf::elf`'s claim as `functional`: its contract states a result (rule claim.functional). | rule `claim.functional` | R89 | `verdict` |
| may | rad2v reads `elf::elf`'s behavior as `total`: it never panics, and it ends (rule behavior.total). | rule `behavior.total` | R90 | `verdict` |
| may | rad2v reads `elf::elf`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R91 | `verdict` |
| status | Proved (crate verdict): `elf::elf` is part of crate `examples/exprc`, whose verdict build succeeded. | the build's evidence, under Proof | S9 | `verdict` |

**Needs and guarantees**

| Plain words | Original clause | Definitions | Ids |
|---|---|---|---|
| When it returns: for some `head` of `List ℕ`, for some `stack` of `ℕ`, the result is `head ++ code.now`, and `length head` is `types.elf-HEADERS`, and `Fits (length result) stack` holds, and `Parses result stack` holds. (template) | `ensures { (head : List ℕ) × (stack : ℕ) × (result ≡ head ++ code.now) × (length head ≡ types.elf-HEADERS) × Fits (length result) stack × Parses result stack }` | `Fits` [D9], `Parses` [D10] | C10, D9, D10 |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `code.len()` | once, unguarded | in the condition `code.len() as u64 > STACK_TOP` | by type (library) | X78, R83 |
| `out_of_memory()` | when `code.len() as u64 > STACK_TOP` | and does not use its result | resolved (library) | X79, R84 |
| `code.len()` | once, unguarded | as an operand of `HEADERS + code.len() as u64` | by type (library) | X80, R85 |
| `out_of_memory()` | when `BASE + size + stack > STACK_TOP` | and does not use its result | resolved (library) | X81, R86 |
| `header(size, stack)` | once, unguarded | and binds its result to `mut file` | resolved to `elf::header` | X82, R87 |
| `file.extend_from_slice(code)` | once, unguarded | and does not use its result | by type (library) | X83, R88 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `file` | always | tail | X84 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `code` | `code` is a parameter; it is used in the condition `code.len() as u64 > STACK_TOP`, in `code.len()`, in the argument `code` of `extend_from_slice`. | V49 |
| `size` | `size` is bound to `HEADERS + code.len() as u64`; it is used in `(8 * size / PAGE + 1) * PAGE`, in the condition `BASE + size + stack > STACK_TOP`, in the argument `size` of `header`. | V50 |
| `stack` | `stack` is bound to `(8 * size / PAGE + 1) * PAGE`; it is used in the condition `BASE + size + stack > STACK_TOP`, and in the argument `stack` of `header`. | V51 |
| `file` | `file` is the result of `header(size, stack)`, known only at run time; it is used in `file.extend_from_slice(code)`, and in the returned value `file`. | V52 |
| `STACK_TOP` | `STACK_TOP` is `0x5555_5555_4000` (`examples/exprc/src/elf.rt:14`). | V45 |
| `HEADERS` | `HEADERS` is `FILE_HEADER + 2 * SEGMENT_HEADER` (`examples/exprc/src/elf.rt:20`), which rad2v does not compute. | V46 |
| `PAGE` | `PAGE` is `4096` (`examples/exprc/src/elf.rt:17`). | V47 |
| `BASE` | `BASE` is `0x40_0000` (`examples/exprc/src/elf.rt:16`). | V48 |

### `elf::header` (`examples/exprc/src/elf.rt:52`, crate `examples/exprc`)

`elf::header` calls `vec!`, `fields`, and ends with `out`. [X86, X87, X96]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| may | Crate `examples/exprc` is marked `#![total]`: by default its functions don't panic, and they end. | `#![total]` | M1 | `verdict` |
| may | rad2v reads `elf::header`'s claim as `functional`: its contract states a result (rule claim.functional). | rule `claim.functional` | R102 | `verdict` |
| may | rad2v reads `elf::header`'s behavior as `total`: it never panics, and it ends (rule behavior.total). | rule `behavior.total` | R103 | `verdict` |
| may | rad2v reads `elf::header`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R104 | `verdict` |
| status | Proved (crate verdict): `elf::header` is part of crate `examples/exprc`, whose verdict build succeeded. | the build's evidence, under Proof | S10 | `verdict` |

**Needs and guarantees**

| Plain words | Original clause | Definitions | Ids |
|---|---|---|---|
| It needs: `stack % elf-PAGE` is `0`, and `8 * size` is less than `stack`, and `elf-BASE + size + stack` is at most `elf-STACK_TOP` (`Fits` unfolded once). | `requires { Fits size stack }` | `Fits` [D9] | C11, D9 |
| When it returns (`size`): `length result` is `types.elf-HEADERS`. (template) | `ensures { length result ≡ types.elf-HEADERS }` | none | C12 |
| When it returns (`parses`): for every `code` of `List ℕ`, if `length (result ++ code)` is `size`, then `Parses (result ++ code) stack` holds. (template) | `ensures { (code : List ℕ) → length (result ++ code) ≡ size → Parses (result ++ code) stack }` | `Parses` [D10] | C13, D10 |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `vec![0x7F, b'E', b'L', b'F', 2, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0]` | once, unguarded | and binds its result to `mut out` | macro | X86, R92 |
| `fields(&mut out, 2, &[ET_EXEC, EM_X86_64])` | once, unguarded | and does not use its result | resolved to `elf::fields` | X87, R93 |
| `fields(&mut out, 4, &[1])` | once, unguarded | and does not use its result | resolved to `elf::fields` | X88, R94 |
| `fields(&mut out, 8, &[BASE + HEADERS, FILE_HEADER, 0])` | once, unguarded | and does not use its result | resolved to `elf::fields` | X89, R95 |
| `fields(&mut out, 4, &[0])` | once, unguarded | and does not use its result | resolved to `elf::fields` | X90, R96 |
| `fields(&mut out, 2, &[FILE_HEADER, SEGMENT_HEADER, 2, 0, 0, 0])` | once, unguarded | and does not use its result | resolved to `elf::fields` | X91, R97 |
| `fields(&mut out, 4, &[PT_LOAD, READ_EXECUTE])` | once, unguarded | and does not use its result | resolved to `elf::fields` | X92, R98 |
| `fields(&mut out, 8, &[0, BASE, BASE, size, size, PAGE])` | once, unguarded | and does not use its result | resolved to `elf::fields` | X93, R99 |
| `fields(&mut out, 4, &[PT_LOAD, READ_WRITE])` | once, unguarded | and does not use its result | resolved to `elf::fields` | X94, R100 |
| `fields( &mut out, 8, &[0, STACK_TOP - stack, STACK_TOP - stack, 0, stack, PAGE], )` | once, unguarded | and does not use its result | resolved to `elf::fields` | X95, R101 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `out` | always | tail | X96 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `size` | `size` is a parameter; it is used in the argument `&[0, BASE, BASE, size, size, PAGE]` of `fields`. | V60 |
| `stack` | `stack` is a parameter; it is used in the argument `&[0, STACK_TOP - stack, STACK_TOP - stack, 0, stack, PAGE]` of `fields`. | V61 |
| `out` | `out` is the result of `vec![0x7F, b'E', b'L', b'F', 2, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0]`, known only at run time; it is used in the argument `&mut out` of `fields`, and in the returned value `out`. | V62 |
| `ET_EXEC` | `ET_EXEC` is `2` (`examples/exprc/src/elf.rt:22`). | V53 |
| `EM_X86_64` | `EM_X86_64` is `62` (`examples/exprc/src/elf.rt:23`). | V54 |
| `BASE` | `BASE` is `0x40_0000` (`examples/exprc/src/elf.rt:16`). | V48 |
| `HEADERS` | `HEADERS` is `FILE_HEADER + 2 * SEGMENT_HEADER` (`examples/exprc/src/elf.rt:20`), which rad2v does not compute. | V46 |
| `FILE_HEADER` | `FILE_HEADER` is `64` (`examples/exprc/src/elf.rt:18`). | V55 |
| `SEGMENT_HEADER` | `SEGMENT_HEADER` is `56` (`examples/exprc/src/elf.rt:19`). | V56 |
| `PT_LOAD` | `PT_LOAD` is `1` (`examples/exprc/src/elf.rt:24`). | V57 |
| `READ_EXECUTE` | `READ_EXECUTE` is `0b101` (`examples/exprc/src/elf.rt:25`), which rad2v does not compute. | V58 |
| `PAGE` | `PAGE` is `4096` (`examples/exprc/src/elf.rt:17`). | V47 |
| `READ_WRITE` | `READ_WRITE` is `0b110` (`examples/exprc/src/elf.rt:26`), which rad2v does not compute. | V59 |
| `STACK_TOP` | `STACK_TOP` is `0x5555_5555_4000` (`examples/exprc/src/elf.rt:14`). | V45 |

### `elf::fields` (`examples/exprc/src/elf.rt:83`, crate `examples/exprc`)

"Numbers that take `width` bytes each." (author's words) [A13]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| does | "Numbers that take `width` bytes each." (author's words) | `/// comment` | A13 | n/a (comment) |
| does | `elf::fields` repeats `while let [first, rest @ ..] = values`; it leaves the loop when `values` does not match `[first, rest @ ..]`. | `while let [first, rest @ ..] = values` | X99 | n/a (code) |
| may | Crate `examples/exprc` is marked `#![total]`: by default its functions don't panic, and they end. | `#![total]` | M1 | `verdict` |
| may | rad2v reads `elf::fields`'s claim as `functional`: its contract states a result (rule claim.functional). | rule `claim.functional` | R106 | `verdict` |
| may | rad2v reads `elf::fields`'s behavior as `total`: it never panics, and it ends (rule behavior.total). | rule `behavior.total` | R107 | `verdict` |
| may | rad2v reads `elf::fields`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R108 | `verdict` |
| status | Proved (crate verdict): `elf::fields` is part of crate `examples/exprc`, whose verdict build succeeded. | the build's evidence, under Proof | S11 | `verdict` |

**Needs and guarantees**

| Plain words | Original clause | Definitions | Ids |
|---|---|---|---|
| When it returns: for some `bytes` of `List ℕ`, `out.new` is `out.old ++ bytes`, and `as_bytes bytes` is `flatMap (bytes_of width) values.now`. (template) | `ensures { (bytes : List ℕ) × (out.new ≡ out.old ++ bytes) × (as_bytes bytes ≡ flatMap (bytes_of width) values.now) }` | `as_bytes` [D7], `bytes_of` [D8] | C14, D7, D8, D11 |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `little_endian(out, width, *first)` | in each iteration of `while let [first, rest @ ..] = values` | and does not use its result | resolved to `assembler::little_endian` | X98, R105 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `()` | after the loop `while let [first, rest @ ..] = values` ends | tail | X100 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `out` | `out` is a parameter; it is used in the argument `out` of `little_endian`. | V63 |
| `width` | `width` is a parameter; it is used in the argument `width` of `little_endian`. | V64 |
| `values` | `values` is a parameter; it is used in the condition `let [first, rest @ ..] = values`. | V65 |
| `first` | `first` is bound to `values` through the pattern `[first, rest @ ..]`; it is used in the argument `*first` of `little_endian`. | V66 |
| `rest` | `rest` is bound to `values` through the pattern `[first, rest @ ..]`; it is used in `rest`, which is assigned to `values`. | V67 |
| `values` | `values` is set to `rest`, which reads `rest`; `values` is in the condition of `while let [first, rest @ ..] = values`. | V68 |

### `expr::free` (`examples/exprc/src/expr.rt:75`, crate `examples/exprc`)

`expr::free` calls `pop`, `push`, `destroy_empty`, and ends with `()`. [X160, X161, X164, X166]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| does | `expr::free` repeats `while let Some(expr) = exprs.pop()`; it leaves the loop when `exprs.pop()` does not match `Some(expr)`. | `while let Some(expr) = exprs.pop()` | X165 | n/a (code) |
| may | Crate `examples/exprc` is marked `#![total]`: by default its functions don't panic, and they end. | `#![total]` | M1 | `verdict` |
| promises | `expr::free` has no clause and no mark of its own: Rattle's default promise (no undefined behavior, no IO of its own) and its crate's marks apply. | no clause | M2 | `verdict` |
| may | rad2v reads `expr::free`'s claim as `safe`: its contract states no result, only Rattle's default promise of no undefined behavior (rule claim.safe). | rule `claim.safe` | R195 | `verdict` |
| may | rad2v reads `expr::free`'s behavior as `total`: it never panics, and it ends (rule behavior.total). | rule `behavior.total` | R196 | `verdict` |
| may | rad2v reads `expr::free`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R197 | `verdict` |
| status | Proved (crate verdict): `expr::free` is part of crate `examples/exprc`, whose verdict build succeeded. | the build's evidence, under Proof | S19 | `verdict` |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `exprs.pop()` | once, unguarded | in the condition `let Some(expr) = exprs.pop()` | by type (library) | X160, R187 |
| `exprs.push(*operand)` | in each iteration of `while let Some(expr) = exprs.pop()`, on arm `Expr::Un(_, operand)` of `match expr` | — | by type (library) | X161, R190 |
| `exprs.push(*left)` | in each iteration of `while let Some(expr) = exprs.pop()`, on arm `Expr::Bin(_, left, right)` of `match expr` | and does not use its result | by type (library) | X162, R192 |
| `exprs.push(*right)` | in each iteration of `while let Some(expr) = exprs.pop()`, on arm `Expr::Bin(_, left, right)` of `match expr` | and does not use its result | by type (library) | X163, R193 |
| `exprs.destroy_empty()` | after the loop `while let Some(expr) = exprs.pop()` ends | and does not use its result | by type (library) | X164, R194 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `()` | after the loop `while let Some(expr) = exprs.pop()` ends | tail | X166 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `exprs` | `exprs` is a parameter; it is used in the condition `let Some(expr) = exprs.pop()`, in `exprs.push(*operand)`, in `exprs.push(*left)`, in `exprs.push(*right)`, and 1 more place(s). | V94 |
| `expr` | `expr` is bound to `exprs.pop()` through the pattern `Some(expr)`; it is used as the scrutinee `expr`. | V95 |
| `operand` | `operand` is bound to `expr` through the pattern `Expr::Un(_, operand)`; it is used in the argument `*operand` of `push`. | V96 |
| `left` | `left` is bound to `expr` through the pattern `Expr::Bin(_, left, right)`; it is used in the argument `*left` of `push`. | V97 |
| `right` | `right` is bound to `expr` through the pattern `Expr::Bin(_, left, right)`; it is used in the argument `*right` of `push`. | V98 |

### `expr::Expr::eval` (`examples/exprc/src/expr.rt:62`, crate `examples/exprc`)

"It recurses, so the compiler never calls it." (author's words) [A16]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| does | "It recurses, so the compiler never calls it." (author's words) | `/// comment` | A16 | n/a (comment) |
| may | Crate `examples/exprc` is marked `#![total]`: by default its functions don't panic, and they end. | `#![total]` | M1 | `verdict` |
| may | rad2v reads `expr::Expr::eval`'s claim as `functional`: its contract states a result (rule claim.functional). | rule `claim.functional` | R183 | `verdict` |
| may | rad2v reads `expr::Expr::eval`'s behavior as `total`: it never panics, and it ends (rule behavior.total). | rule `behavior.total` | R184 | `verdict` |
| may | rad2v reads `expr::Expr::eval`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R185 | `verdict` |
| status | Proved (crate verdict): `expr::Expr::eval` is part of crate `examples/exprc`, whose verdict build succeeded. | the build's evidence, under Proof | S18 | `verdict` |

**Needs and guarantees**

| Plain words | Original clause | Definitions | Ids |
|---|---|---|---|
| When it returns: `word result` is `twin.eval self.now`. (template) | `ensures { word result ≡ twin.eval self.now }` | `eval` [D13], `slot` [D22] | C22, D13, D22 |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `n.cast_unsigned()` | on arm `Expr::Const(n)` of `match self` | and returns its result | ambiguous: 16 candidates, listed in the `.rad2v` | X150, R175 |
| `operand.eval()` | on arm `Expr::Un(op, operand)` of `match self` | — | by name to `expr::Expr::eval` | X151, R178 |
| `op.eval(operand.eval())` | on arm `Expr::Un(op, operand)` of `match self` | and returns its result | by name to `expr::UnOp::eval` | X152, R177 |
| `left.eval()` | on arm `Expr::Bin(op, left, right)` of `match self` | — | by name to `expr::Expr::eval` | X153, R181 |
| `right.eval()` | on arm `Expr::Bin(op, left, right)` of `match self` | — | by name to `expr::Expr::eval` | X154, R182 |
| `op.eval(left.eval(), right.eval())` | on arm `Expr::Bin(op, left, right)` of `match self` | and returns its result | by name to `expr::BinOp::eval` | X155, R180 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `n.cast_unsigned()` | on arm `Expr::Const(n)` of `match self` | tail | X156 |
| `op.eval(operand.eval())` | on arm `Expr::Un(op, operand)` of `match self` | tail | X157 |
| `op.eval(left.eval(), right.eval())` | on arm `Expr::Bin(op, left, right)` of `match self` | tail | X158 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `n` | `n` is bound to `self` through the pattern `Expr::Const(n)`; it is used in `n.cast_unsigned()`. | V88 |
| `op` | `op` is bound to `self` through the pattern `Expr::Un(op, operand)`; it is used in `op.eval(operand.eval())`. | V89 |
| `operand` | `operand` is bound to `self` through the pattern `Expr::Un(op, operand)`; it is used in the argument `operand.eval()` of `eval`. | V90 |
| `op` | `op` is bound to `self` through the pattern `Expr::Bin(op, left, right)`; it is used in `op.eval(left.eval(), right.eval())`. | V91 |
| `left` | `left` is bound to `self` through the pattern `Expr::Bin(op, left, right)`; it is used in the argument `left.eval()` of `eval`. | V92 |
| `right` | `right` is bound to `self` through the pattern `Expr::Bin(op, left, right)`; it is used in the argument `right.eval()` of `eval`. | V93 |

### `expr::UnOp::eval` (`examples/exprc/src/expr.rt:35`, crate `examples/exprc`)

`expr::UnOp::eval` calls `wrapping_neg`, and ends with `x.wrapping_neg()` or `!x`. [X136, X137, X138]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| may | Crate `examples/exprc` is marked `#![total]`: by default its functions don't panic, and they end. | `#![total]` | M1 | `verdict` |
| may | rad2v reads `expr::UnOp::eval`'s claim as `functional`: its contract states a result (rule claim.functional). | rule `claim.functional` | R165 | `verdict` |
| may | rad2v reads `expr::UnOp::eval`'s behavior as `total`: it never panics, and it ends (rule behavior.total). | rule `behavior.total` | R166 | `verdict` |
| may | rad2v reads `expr::UnOp::eval`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R167 | `verdict` |
| status | Proved (crate verdict): `expr::UnOp::eval` is part of crate `examples/exprc`, whose verdict build succeeded. | the build's evidence, under Proof | S16 | `verdict` |

**Needs and guarantees**

| Plain words | Original clause | Definitions | Ids |
|---|---|---|---|
| When it returns: `word result` is `twin.UnOp-eval self (word x)`. (template) | `ensures { word result ≡ twin.UnOp-eval self (word x) }` | `UnOp-eval` [D19], `slot` [D22] | C20, D19, D22 |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `x.wrapping_neg()` | on arm `UnOp::Neg` of `match self` | and returns its result | by type (library) | X136, R164 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `x.wrapping_neg()` | on arm `UnOp::Neg` of `match self` | tail | X137 |
| `!x` | on arm `UnOp::Not` of `match self` | tail | X138 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `x` | `x` is a parameter; it is used in `x.wrapping_neg()`, and in the returned value `!x`. | V85 |

### `expr::BinOp::eval` (`examples/exprc/src/expr.rt:46`, crate `examples/exprc`)

`expr::BinOp::eval` calls `wrapping_add`, `wrapping_sub`, `wrapping_mul`, and ends with `x.wrapping_add(y)` or `x.wrapping_sub(y)` or `x.wrapping_mul(y)` or `x & y` (or more). [X140, X141, X142, X143, X144, X145, X146, X147, X148]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| may | Crate `examples/exprc` is marked `#![total]`: by default its functions don't panic, and they end. | `#![total]` | M1 | `verdict` |
| may | rad2v reads `expr::BinOp::eval`'s claim as `functional`: its contract states a result (rule claim.functional). | rule `claim.functional` | R171 | `verdict` |
| may | rad2v reads `expr::BinOp::eval`'s behavior as `total`: it never panics, and it ends (rule behavior.total). | rule `behavior.total` | R172 | `verdict` |
| may | rad2v reads `expr::BinOp::eval`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R173 | `verdict` |
| status | Proved (crate verdict): `expr::BinOp::eval` is part of crate `examples/exprc`, whose verdict build succeeded. | the build's evidence, under Proof | S17 | `verdict` |

**Needs and guarantees**

| Plain words | Original clause | Definitions | Ids |
|---|---|---|---|
| When it returns: `word result` is `twin.BinOp-eval self (word x) (word y)`. (template) | `ensures { word result ≡ twin.BinOp-eval self (word x) (word y) }` | `BinOp-eval` [D21], `slot` [D22] | C21, D21, D22 |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `x.wrapping_add(y)` | on arm `BinOp::Add` of `match self` | and returns its result | by type (library) | X140, R168 |
| `x.wrapping_sub(y)` | on arm `BinOp::Sub` of `match self` | and returns its result | by type (library) | X141, R169 |
| `x.wrapping_mul(y)` | on arm `BinOp::Mul` of `match self` | and returns its result | by type (library) | X142, R170 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `x.wrapping_add(y)` | on arm `BinOp::Add` of `match self` | tail | X143 |
| `x.wrapping_sub(y)` | on arm `BinOp::Sub` of `match self` | tail | X144 |
| `x.wrapping_mul(y)` | on arm `BinOp::Mul` of `match self` | tail | X145 |
| `x & y` | on arm `BinOp::And` of `match self` | tail | X146 |
| `x \| y` | on arm `BinOp::Or` of `match self` | tail | X147 |
| `x ^ y` | on arm `BinOp::Xor` of `match self` | tail | X148 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `x` | `x` is a parameter; it is used in `x.wrapping_add(y)`, in `x.wrapping_sub(y)`, in `x.wrapping_mul(y)`, in `x & y`, and 2 more place(s). | V86 |
| `y` | `y` is a parameter; it is used in the argument `y` of `wrapping_add`, in the argument `y` of `wrapping_sub`, in the argument `y` of `wrapping_mul`, in `x & y`, and 2 more place(s). | V87 |

### `interpret` (`examples/exprc/src/lib.rt:25`, crate `examples/exprc`)

"What a compiled program should print." (author's words) [A17]

**Features**

| Group | Feature | How it is established | Basis | Proved? |
|---|---|---|---|---|
| does | "What a compiled program should print." (author's words) | `/// comment` | A17 | n/a (comment) |
| may | Crate `examples/exprc` is marked `#![total]`: by default its functions don't panic, and they end. | `#![total]` | M1 | `verdict` |
| may | rad2v reads `interpret`'s claim as `functional`: its contract states a result (rule claim.functional). | rule `claim.functional` | R202 | `verdict` |
| may | rad2v reads `interpret`'s behavior as `total`: it never panics, and it ends (rule behavior.total). | rule `behavior.total` | R203 | `verdict` |
| may | rad2v reads `interpret`'s IO as confined: it does no IO beyond what its clauses about IO allow (rule io.confined). | rule `io.confined` | R204 | `verdict` |
| status | Proved (crate verdict): `interpret` is part of crate `examples/exprc`, whose verdict build succeeded. | the build's evidence, under Proof | S20 | `verdict` |

**Needs and guarantees**

| Plain words | Original clause | Definitions | Ids |
|---|---|---|---|
| When it returns: the result is `twin.interpret expr.now`. (template) | `ensures { result ≡ twin.interpret expr.now }` | `interpret` [D23] | C23, D23 |

**Calls**

| Call | When | Result | Resolution | Ids |
|---|---|---|---|---|
| `expr.eval()` | once, unguarded | and calls `.to_string` on its result in `expr.eval().cast_signed().to_string()` | by type to `expr::Expr::eval` | X168, R198 |
| `expr.eval().cast_signed()` | once, unguarded | and calls `.to_string` on its result in `expr.eval().cast_signed().to_string()` | by type (library) | X169, R199 |
| `expr.eval().cast_signed().to_string()` | once, unguarded | and binds its result to `mut text` | ambiguous: 3 candidates, listed in the `.rad2v` | X170, R200 |
| `text.push('\n')` | once, unguarded | and does not use its result | ambiguous: 11 candidates, listed in the `.rad2v` | X171, R201 |

**Ends**

| Ends with | When | How | Ids |
|---|---|---|---|
| `text` | always | tail | X172 |

**Values and data flow**

| Name | Where its value comes from, and where it goes | Ids |
|---|---|---|
| `expr` | `expr` is a parameter; it is used in `expr.eval().cast_signed().to_string()`. | V99 |
| `text` | `text` is the result of `expr.eval().cast_signed().to_string()`, known only at run time; it is used in `text.push('\n')`, and in the returned value `text`. | V100 |

</details>

## 3. Proof, in plain English

Proof: of this workspace's 2 crates, 2 have a verdict and 0 do not. By the calls that rad2v resolved, its functions also use code outside this project that has a verdict of its own in this evidence: Rattle's library crates `alloc` (20 functions), `core` (9 functions), `std` (2 functions). [S64, S65, S66, S67, S68]

- `cli`: proved; the verdict build covers 10 of its 10 functions. By the calls that rad2v resolved, its functions also use code outside this project that has a verdict of its own in this evidence: Rattle's library crates `alloc` (4 functions), `core` (3 functions), `std` (2 functions). [S65, S66, S67, S68]
- `exprc`: proved; the verdict build covers 31 of its 31 functions. By the calls that rad2v resolved, its functions also use code outside this project that has a verdict of its own in this evidence: Rattle's library crates `alloc` (16 functions), `core` (6 functions). [S64, S66, S67]

### Crate `examples/exprc/cli`

<details>
<summary>Show what was checked, function by function</summary>

#### What was checked

Rattle's compiler checked crate `examples/exprc/cli`'s functions against their contracts and accepted the proof: 10 of 10 are proved. [S65, S32, S33, S34, S35, S36, S37, S38, S39]

#### Function by function

- All 10 functions: It has no clause of its own, so Rattle's default promise applies: no undefined behavior, and no IO of its own. [G1, S32, S33, S34, S35, S36, S37, S38, S39, S40, S41]
- Every function but `main`, `read_input`, `write_all`: It does no IO beyond its contract. [R344, R364, R370, R375, R384, R391, R395, S35, S36, S37, S38, S39, S40, S41]

| Function | What is proved | Not claimed | Ids |
|---|---|---|---|
| `main` | Proved: what the lines above say of it, and no more. | That it ends; that it doesn't panic; anything about its result; what IO it does (it may exit and do any IO). | F32, S32, R314, R315, R316 |
| `read_input` | Proved: what the lines above say of it, and no more. | That it ends; that it doesn't panic; anything about its result; what IO it does (it may exit and do any IO). | F33, S33, R321, R322, R323 |
| `write_all` | Proved: what the lines above say of it, and no more. | That it ends; that it doesn't panic; anything about its result; what IO it does (it may exit and do any IO). | F34, S34, R327, R328, R329 |
| `parse::parse` | Proved: what the lines above say of it, and no more. | That it ends; that it doesn't panic; anything about its result. | F35, S35, R342, R343, R344 |
| `parse::read_word` | Proved: what the lines above say of it, and no more. | That it ends; that it doesn't panic; anything about its result. | F36, S36, R362, R363, R364 |
| `parse::pop` | Proved: what the lines above say of it, and no more. | That it ends; that it doesn't panic; anything about its result. | F37, S37, R368, R369, R370 |
| `parse::unary_op` | Proved: what the lines above say of it, and no more. | That it ends; that it doesn't panic; anything about its result. | F38, S38, R373, R374, R375 |
| `parse::binary_op` | Proved: what the lines above say of it, and no more. | That it ends; that it doesn't panic; anything about its result. | F39, S39, R382, R383, R384 |
| `parse::number` | Proved: what the lines above say of it, and no more. | That it ends; that it doesn't panic; anything about its result. | F40, S40, R389, R390, R391 |
| `parse::is_space` | Proved: what the lines above say of it, and no more. | That it ends; that it doesn't panic; anything about its result. | F41, S41, R393, R394, R395 |

#### What the proof rests on

- It uses the contracts of at least 11 library function(s): `vec::Vec::new`, `io::read`, `vec::editing::Vec::extend_from_slice`, `vec::Vec::push`, `vec::Vec::len`, `vec::editing::Vec::pop`, `option::Option::unwrap`, `boxed::Box::new`, 3 more. Their crates `alloc`, `core`, `std` were proved by verdicts of their own. [S42, S46, S58, S43, S59, S44, S45, S51, S48, S60, S61, S62, S50, S63, M13, M14, M15] <details><summary>More</summary>The `BUILD.bazel` of library crate `alloc` lists 3 module(s) as `unproved`: `alloc-unproved`, `object-unproved`, `vec-unproved`. (`library/alloc/BUILD.bazel:11`) The `BUILD.bazel` of library crate `core` lists 4 module(s) as `unproved`: `any-outline-unproved`, `mem-unproved`, `object-unproved`, `slice-disjoint-unproved`. (`library/core/BUILD.bazel:11`) The `BUILD.bazel` of library crate `std` lists 5 module(s) as `unproved`: `error-unproved`, `object-unproved`, `rc-object-counts-unproved`, `string-unproved`, `sync-arc-object-counts-unproved`. (`library/std/BUILD.bazel:12`)</details>
- No list of axioms was captured; the build writes one only when the crate's rule allows axioms. [S65, G2]
- One build proves every function that its crate's rule covers, or none. [G3]

#### What it does not tell you

- Whether the contract asks for what you wanted: nothing checks that. [G4]
- What happens in one run: its values, time and memory. [G5]
- Anything about code outside this crate. [G6]

<details>
<summary>Show evidence</summary>

Command: `bazel build --color=no --curses=no --noshow_progress --keep_going --build_event_json_file=/home/builder/evidence/corpus/verdicts/bep.json //examples/chunks:chunks //examples/chunks/tests:tests //examples/exprc:exprc //examples/exprc/cli:cli //examples/ray_tracer/avx2/machine:machine //examples/ray_tracer/avx2/width:width //examples/ray_tracer/avx512/machine:machine //examples/ray_tracer/avx512/wi…`. Exit status: 1. Captured in: `verdicts/bep.json` (sha256 `baefcea4370e`, redacted copy). [S65]

</details>

</details>

### Crate `examples/exprc`

<details>
<summary>Show what was checked, function by function</summary>

#### What was checked

Rattle's compiler checked crate `examples/exprc`'s functions against their contracts and accepted the proof: 31 of 31 are proved. [S64, S1, S2, S3, S4, S5, S6, S7, S8]

#### Function by function

- All 31 functions: It never panics. It always ends. It does no IO beyond its contract. [R4, R47, R57, R64, R71, R74, R77, R81, R90, R103, R107, R120, R148, R153, R162, R166, R172, R184, R196, R203, R208, R219, R227, R233, R248, R258, R263, R280, R286, R294, R302, R5, R48, R58, R65, R72, R75, R78, R82, R91, R104, R108, R121, R149, R154, R163, R167, R173, R185, R197, R204, R209, R220, R228, R234, R249, R259, R264, R281, R287, R295, R303, S1, S2, S3, S4, S5, S6, S7, S8, S9, S10, S11, S12, S13, S14, S15, S16, S17, S18, S19, S20, S21, S22, S23, S24, S25, S26, S27, S28, S29, S30, S31]
- `assembler::encode`, `assembler::encode_mov_imm`, `assembler::encode_alu`, `assembler::encode_jump`: When it returns: for some `bytes` of `List ℕ`, `code.new` is `code.old ++ bytes`, and "In 64-bit mode, every processor's decoder reads these bytes as this instruction." (author's words, on [`Encodes`](#encodes-examplesexprcspecsassemblerantt81)). [C2, D2, A25, C3, D3, C4, D4, C5, D5, S2, S3, S4, S5]
- The compiler checked the definitions, not the author's words quoted here. [G7]

| Function | What is proved | Not claimed | Ids |
|---|---|---|---|
| `assembler::assemble` | Proved: When it returns: `model.EncodesAll result instrs.now` holds (words below). <details><summary>More</summary>`model.EncodesAll result instrs.now` says: depending on `instrs.now`: when `[]`, the result is `[]`; when `instr ∷ rest`, for some `first` of `List ℕ`, for some `later` of `List ℕ`, the result is `first ++ later`, and "In 64-bit mode, every processor's decoder reads these bytes as this instruction." (author's words, on [`Encodes`](#encodes-examplesexprcspecsassemblerantt81)), and `EncodesAll later rest` holds.</details> | Nothing, of the four points that rad2v checks. | F1, S1, C1, D1, D2, A25, R3, R4, R5 |
| `assembler::encode` | Proved: what the lines above say of it, and no more. | Nothing, of the four points that rad2v checks. | F2, S2, R46, R47, R48 |
| `assembler::encode_mov_imm` | Proved: what the lines above say of it, and no more. | Nothing, of the four points that rad2v checks. | F3, S3, R56, R57, R58 |
| `assembler::encode_alu` | Proved: what the lines above say of it, and no more. | Nothing, of the four points that rad2v checks. | F4, S4, R63, R64, R65 |
| `assembler::encode_jump` | Proved: what the lines above say of it, and no more. | Nothing, of the four points that rad2v checks. | F5, S5, R70, R71, R72 |
| `assembler::mod_rm` | Proved: When it returns: the result is `0xC0 + 8 * reg + rm`. It needs: `reg` is less than `8`, and `rm` is less than `8`. | Nothing, of the four points that rad2v checks. | F6, S6, C7, C6, R73, R74, R75 |
| `assembler::number` | Proved: When it returns: the result is `model.Gpr-number r`, and `result` is less than `8`. | Nothing, of the four points that rad2v checks. | F7, S7, C8, R76, R77, R78 |
| `assembler::little_endian` | Proved: When it returns: for some `bytes` of `List ℕ`, `out.new` is `out.old ++ bytes`, and `as_bytes bytes` is `model.bytes_of width value` ([`as_bytes`](#as_bytes-examplesexprcspecsprocessantt65): no plain wording yet) ([`bytes_of`](#bytes_of-examplesexprcspecsassemblerantt92): no plain wording yet). | Nothing, of the four points that rad2v checks. | F8, S8, C9, D7, D8, R80, R81, R82 |
| `elf::elf` | Proved: When it returns: for some `head` of `List ℕ`, for some `stack` of `ℕ`, the result is `head ++ code.now`, and `length head` is `types.elf-HEADERS`, and `stack % elf-PAGE` is `0`, and `8 * (length result)` is less than `stack`, and `elf-BASE + (length result) + stack` is at most `elf-STACK_TOP` (from [`Fits`](#fits-examplesexprcspecselfantt52)), and `Elf.parse (file result)` is `some (image (length result) stack)` ([`file`](#file-examplesexprcspecsprocessantt68): no plain wording yet) ([`image`](#image-examplesexprcspecselfantt19): "The whole file is code, and the stack lies above it.", author's words) (from [`Parses`](#parses-examplesexprcspecselfantt58)). | Nothing, of the four points that rad2v checks. | F9, S9, C10, D9, D10, D39, D40, A26, R89, R90, R91 |
| `elf::header` | Proved: When it returns (`size`): `length result` is `types.elf-HEADERS`. When it returns (`parses`): for every `code` of `List ℕ`, if `length (result ++ code)` is `size`, then `Elf.parse (file (result ++ code))` is `some (image (length (result ++ code)) stack)` ([`file`](#file-examplesexprcspecsprocessantt68): no plain wording yet) ([`image`](#image-examplesexprcspecselfantt19): "The whole file is code, and the stack lies above it.", author's words) (from [`Parses`](#parses-examplesexprcspecselfantt58)). It needs: `stack % elf-PAGE` is `0`, and `8 * size` is less than `stack`, and `elf-BASE + size + stack` is at most `elf-STACK_TOP` (from [`Fits`](#fits-examplesexprcspecselfantt52)). | Nothing, of the four points that rad2v checks. | F10, S10, C12, C13, D10, D39, D40, A26, C11, D9, R102, R103, R104 |
| `elf::fields` | Proved: When it returns: for some `bytes` of `List ℕ`, `out.new` is `out.old ++ bytes`, and `as_bytes bytes` is `flatMap (bytes_of width) values.now` ([`as_bytes`](#as_bytes-examplesexprcspecsprocessantt65): no plain wording yet) ([`bytes_of`](#bytes_of-examplesexprcspecsassemblerantt92): no plain wording yet). | Nothing, of the four points that rad2v checks. | F11, S11, C14, D7, D8, R106, R107, R108 |
| `evaluate::evaluate` | Proved: When it returns: "It needs at most a word of stack for each of its bytes." (author's words, on [`Computes`](#computes-examplesexprcspecsmachineantt146), with `code` = `result`, `value` = `(twin.eval expr)`). <details><summary>More</summary>[`eval`](#eval-examplesexprcspecstwinsantt27): what the function `expr::Expr::eval` returns, read as `word result`, by its contract, of which its author says "It recurses, so the compiler never calls it.".</details> | Nothing, of the four points that rad2v checks. | F12, S12, C15, D12, A14, D13, F18, C22, A16, R119, R120, R121 |
| `evaluate::visit` | Proved: When it returns (`suffices`): for every `code` of `List ℕ`, if "The last task's code comes first." (author's words, on [`DoesAll`](#doesall-examplesexprcspecsevaluateantt21)), then "The last task's code comes first." (author's words, on [`DoesAll`](#doesall-examplesexprcspecsevaluateantt21)). When it returns (`shrinks`): `turns tasks.new` is less than `turns tasks.old + 4 * nodes expr` ([`turns`](#turns-examplesexprcspecsevaluateantt32): "A bound on the turns of the loop that they take.", author's words) ([`nodes`](#nodes-examplesexprcspecsevaluateantt26): no plain wording yet). | Nothing, of the four points that rad2v checks. | F13, S13, C16, D14, A27, C17, D16, A28, D15, R147, R148, R149 |
| `evaluate::unary` | Proved: When it returns: for every `code` of `List ℕ`, if "In 64-bit mode, every processor's decoder reads these bytes as this instruction." (author's words, on [`Encodes`](#encodes-examplesexprcspecsassemblerantt81)), then "The code keeps the stack, and makes no system call." (author's words, on [`SetsRax`](#setsrax-examplesexprcspecsmachineantt139), with `depth` = `0`, `result` = `λ before. twin.UnOp-eval op (rax before)`). <details><summary>More</summary>[`UnOp-eval`](#unop-eval-examplesexprcspecstwinsantt15): no plain wording yet. [`rax`](#rax-examplesexprcspecsmachineantt68): no plain wording yet.</details> | Nothing, of the four points that rad2v checks. | F14, S14, C18, D17, A29, D19, D18, D2, A25, R152, R153, R154 |
| `evaluate::binary` | Proved: When it returns: for every `code` of `List ℕ`, if "In 64-bit mode, every processor's decoder reads these bytes as this instruction." (author's words, on [`Encodes`](#encodes-examplesexprcspecsassemblerantt81)), then "The code keeps the stack, and makes no system call." (author's words, on [`SetsRax`](#setsrax-examplesexprcspecsmachineantt139), with `depth` = `0`, `result` = `λ before. twin.BinOp-eval op (rax before) (rcx before)`). <details><summary>More</summary>[`BinOp-eval`](#binop-eval-examplesexprcspecstwinsantt19): no plain wording yet. [`rax`](#rax-examplesexprcspecsmachineantt68): no plain wording yet. [`rcx`](#rcx-examplesexprcspecsmachineantt71): no plain wording yet.</details> | Nothing, of the four points that rad2v checks. | F15, S15, C19, D17, A29, D21, D18, D20, D2, A25, R161, R162, R163 |
| `expr::UnOp::eval` | Proved: When it returns: `word result` is `twin.UnOp-eval self (word x)` ([`UnOp-eval`](#unop-eval-examplesexprcspecstwinsantt15): no plain wording yet). | Nothing, of the four points that rad2v checks. | F16, S16, C20, D19, R165, R166, R167 |
| `expr::BinOp::eval` | Proved: When it returns: `word result` is `twin.BinOp-eval self (word x) (word y)` ([`BinOp-eval`](#binop-eval-examplesexprcspecstwinsantt19): no plain wording yet). | Nothing, of the four points that rad2v checks. | F17, S17, C21, D21, R171, R172, R173 |
| `expr::Expr::eval` | Proved: When it returns: `word result` is `twin.eval self.now` ([`eval`](#eval-examplesexprcspecstwinsantt27): the name that contracts use for what this function returns). | Nothing, of the four points that rad2v checks. | F18, S18, C22, D13, R183, R184, R185 |
| `expr::free` | Proved: It has no clause of its own, so Rattle's default promise applies: no undefined behavior, and no IO of its own. | Anything about its result. | F19, S19, G1, R195, R196, R197 |
| [`interpret`](#interpret-examplesexprcspecstwinsantt32) | Proved: When it returns: the result is `twin.interpret expr.now` ([`interpret`](#interpret-examplesexprcspecstwinsantt32): the name that contracts use for what this function returns). | Nothing, of the four points that rad2v checks. | F20, S20, C23, D23, R202, R203, R204 |
| `compile` | Proved: When it returns: "If writes succeed, every fair run prints the text, does nothing else and exits with zero." (author's words, on [`Prints`](#prints-examplesexprcspecsprocessantt104), with `executable` = `result`, `text` = `(twin.interpret expr)`). <details><summary>More</summary>[`interpret`](#interpret-examplesexprcspecstwinsantt32): what the function [`interpret`](#interpret-examplesexprcspecstwinsantt32) returns, by its contract, of which its author says "What a compiled program should print.".</details> | Nothing, of the four points that rad2v checks. | F21, S21, C24, D24, A23, D23, F20, C23, A17, R207, R208, R209 |
| `link::link` | Proved: When it returns: for every [`value`](#value-examplesexprcspecsmachineantt65) of `U64`, if "It needs at most a word of stack for each of its bytes." (author's words, on [`Computes`](#computes-examplesexprcspecsmachineantt146), with `code` = `body.now`), then "If writes succeed, every fair run prints the text, does nothing else and exits with zero." (author's words, on [`Prints`](#prints-examplesexprcspecsprocessantt104), with `executable` = `result`, `text` = `(line value)`). <details><summary>More</summary>[`line`](#line-examplesexprcspecsnumbersantt22): "The number, and a line feed.", author's words. [`value`](#value-examplesexprcspecsmachineantt65): no plain wording yet.</details> | Nothing, of the four points that rad2v checks. | F22, S22, C25, D24, A23, D26, A24, D27, D12, A14, R218, R219, R220 |
| `link::print` | Proved: When it returns (`runs`): "A total Hoare triple, for code in the file that needs `depth` words of stack." (author's words, on [`Triple`](#triple-examplesexprcspecsmachineantt119), with `Pre` = `(λ before. (before.stack ≡ []) × (before.trace ≡ []))`, `code` = `result`, `depth` = `21`, `Post` = `(λ before after. Wrote (line (rax before)) after.trace)`). <details><summary>More</summary>[`Wrote`](#wrote-examplesexprcspecsprocessantt88): "The trace has only writes to standard output, of this text.", author's words. [`line`](#line-examplesexprcspecsnumbersantt22): "The number, and a line feed.", author's words. [`rax`](#rax-examplesexprcspecsmachineantt68): no plain wording yet.</details> | Nothing, of the four points that rad2v checks. | F23, S23, C26, D28, A18, D29, A30, D26, A24, D18, R226, R227, R228 |
| `link::push_char` | Proved: When it returns (`runs`): "A total Hoare triple, for code in the file that needs `depth` words of stack." (author's words, on [`Triple`](#triple-examplesexprcspecsmachineantt119), with `Pre` = `(λ _. ⊤)`, `code` = `result`, `depth` = `1`, `Post` = `λ before after. (after.stack ≡ slot c ∷ before.stack) × (rax after ≡ rax before) × (after.trace ≡ before.trace)`). When it returns (`size`): `length result` is at most `11`. <details><summary>More</summary>[`slot`](#slot-examplesexprcspecsmachineantt83): no plain wording yet. [`rax`](#rax-examplesexprcspecsmachineantt68): no plain wording yet.</details> | Nothing, of the four points that rad2v checks. | F24, S24, C27, D28, A18, D22, D18, C28, R232, R233, R234 |
| `link::push_number` | Proved: When it returns (`runs`): "A total Hoare triple, for code in the file that needs `depth` words of stack." (author's words, on [`Triple`](#triple-examplesexprcspecsmachineantt119), with `Pre` = `(λ _. ⊤)`, `code` = `result`, `depth` = `20`, `Post` = `λ before after. (after.stack ≡ slots (decimal (rax before)) ++ before.stack) × (after.trace ≡ before.trace)`). <details><summary>More</summary>[`slots`](#slots-examplesexprcspecsmachineantt89): no plain wording yet. [`decimal`](#decimal-examplesexprcspecsnumbersantt18): no plain wording yet. [`rax`](#rax-examplesexprcspecsmachineantt68): no plain wording yet.</details> | Nothing, of the four points that rad2v checks. | F25, S25, C29, D28, A18, D31, D30, D18, R247, R248, R249 |
| `link::push_digit` | Proved: When it returns (`runs`): "A total Hoare triple, for code in the file that needs `depth` words of stack." (author's words, on [`Triple`](#triple-examplesexprcspecsmachineantt119), with `Pre` = `(λ _. ⊤)`, `code` = `result`, `depth` = `1`, `Post` = `λ before after. let n = unsigned (rax before) in (after.stack ≡ slot (digit (n % 10)) ∷ before.stack) × (rax after ≡ slot (n / 10)) × (rbx after ≡ rbx before) × (after.trace ≡ before.trace)`). When it returns (`size`): `length result` is at most `39`. <details><summary>More</summary>[`unsigned`](#unsigned-examplesexprcspecsmachineantt77): no plain wording yet. [`rax`](#rax-examplesexprcspecsmachineantt68): no plain wording yet. [`slot`](#slot-examplesexprcspecsmachineantt83): no plain wording yet. [`digit`](#digit-librarycorespecsnumbersdecimalantt21): no plain wording yet. [`rbx`](#rbx-examplesexprcspecsmachineantt74): no plain wording yet.</details> | Nothing, of the four points that rad2v checks. | F26, S26, C30, D28, A18, D34, D18, D22, D32, D33, C31, R257, R258, R259 |
| `link::print_stack` | Proved: When it returns (`runs`): "A total Hoare triple, for code in the file that needs `depth` words of stack." (author's words, on [`Triple`](#triple-examplesexprcspecsmachineantt119), with `Pre` = `(λ before. (before.stack ≢ []) × (before.trace ≡ []))`, `code` = `result`, `depth` = `0`, `Post` = `(λ before after. Wrote (low_bytes before.stack) after.trace)`). <details><summary>More</summary>[`Wrote`](#wrote-examplesexprcspecsprocessantt88): "The trace has only writes to standard output, of this text.", author's words. [`low_bytes`](#low_bytes-examplesexprcspecsmachineantt86): no plain wording yet.</details> | Nothing, of the four points that rad2v checks. | F27, S27, C32, D28, A18, D29, A30, D35, R262, R263, R264 |
| `link::print_and_pop` | Proved: When it returns (`runs`): for every `done` of `List ℕ`, "A total Hoare triple, for code in the file that needs `depth` words of stack." (author's words, on [`Triple`](#triple-examplesexprcspecsmachineantt119), with `Pre` = `(λ before. (before.stack ≢ []) × Wrote done before.trace)`, `code` = `result`, `depth` = `0`, `Post` = `(λ before after. Wrote (done ++ low_bytes (take 1 before.stack)) after.trace × (after.stack ≡ drop 1 before.stack) × (unsigned (rax after) ≡ 8 * length after.stack))`). When it returns (`size`): `length result` is at most `93`. <details><summary>More</summary>[`Wrote`](#wrote-examplesexprcspecsprocessantt88): "The trace has only writes to standard output, of this text.", author's words. [`low_bytes`](#low_bytes-examplesexprcspecsmachineantt86): no plain wording yet. [`unsigned`](#unsigned-examplesexprcspecsmachineantt77): no plain wording yet. [`rax`](#rax-examplesexprcspecsmachineantt68): no plain wording yet.</details> | Nothing, of the four points that rad2v checks. | F28, S28, C33, D28, A18, D29, A30, D35, D34, D18, C34, R279, R280, R281 |
| `link::exit` | Proved: When it returns (`runs`): "The code ends the process, and adds nothing to the trace." (author's words, on [`Exits`](#exits-examplesexprcspecsmachineantt131), with `code` = `result`). When it returns (`size`): `length result` is at most `24`. | Nothing, of the four points that rad2v checks. | F29, S29, C35, D36, A31, C36, R285, R286, R287 |
| `link::if_negative` | Proved: When it returns (`runs`): "A total Hoare triple, for code in the file that needs `depth` words of stack." (author's words, on [`Triple`](#triple-examplesexprcspecsmachineantt119), with `Pre` = `pre`, `code` = `result`, `Post` = `post`). When it returns (`size`): `length result` is at most `length body.now + 6`. It needs (`short`): `length body.now` is less than `128`. <details><summary>More</summary>It needs (`taken`): "A total Hoare triple, for code in the file that needs `depth` words of stack." (author's words, on [`Triple`](#triple-examplesexprcspecsmachineantt119), with `Pre` = `(λ s. pre s × (is_negative (value s r) ≡ true))`, `code` = `body.now`, `Post` = `post`). It needs (`skipped`): for every `s` of `State`, if `pre s` holds, then if `is_negative (value s r)` is `false`, then `post s s` holds ([`is_negative`](#is_negative-examplesexprcspecsmachineantt80): no plain wording yet) ([`value`](#value-examplesexprcspecsmachineantt65): no plain wording yet). [`is_negative`](#is_negative-examplesexprcspecsmachineantt80): no plain wording yet. [`value`](#value-examplesexprcspecsmachineantt65): no plain wording yet.</details> | Nothing, of the four points that rad2v checks. | F30, S30, C43, D28, A18, C44, C40, C41, D38, D27, C42, R293, R294, R295 |
| `link::repeat_until_zero` | Proved: When it returns (`runs`): "A total Hoare triple, for code in the file that needs `depth` words of stack." (author's words, on [`Triple`](#triple-examplesexprcspecsmachineantt119), with `Pre` = `(λ s. invariant s s)`, `code` = `result`, `Post` = `post`). It needs (`short`): `length body + 6` is less than `128`. <details><summary>More</summary>It needs (`turn`): for every `start` of `State`, "A total Hoare triple, for code in the file that needs `depth` words of stack." (author's words, on [`Triple`](#triple-examplesexprcspecsmachineantt119), with `Pre` = `(invariant start)`, `code` = `body`, `depth` = `need`, `Post` = `(λ before after. let left = unsigned (value after r) in (0 < left → invariant start after × (measure after < measure before)) × (left ≡ 0 → post start after))`). It needs (`room`): for every `start`, `now` of `State`, if `invariant start now` holds, then `length now.stack + need` is at most `length start.stack + depth`. [`unsigned`](#unsigned-examplesexprcspecsmachineantt77): no plain wording yet. [`value`](#value-examplesexprcspecsmachineantt65): no plain wording yet.</details> | Nothing, of the four points that rad2v checks. | F31, S31, C53, D28, A18, C50, C51, D34, D27, C52, R301, R302, R303 |

#### What the proof rests on

- It uses the contracts of at least 14 library function(s): `vec::Vec::new`, `vec::editing::Vec::extend_from_slice`, `vec::Vec::push`, `num::signed::signs::i64::cast_unsigned`, `vec::editing::Vec::pop`, `vec::Vec::destroy_empty`, `slice::RefSlice::len`, `vec::Vec::len`, 6 more. Their crates `alloc`, `core` were proved by verdicts of their own. [S42, S46, S43, S44, S45, S47, S48, S49, S50, S51, S52, S53, S54, S55, S56, S57, M13, M14] <details><summary>More</summary>The `BUILD.bazel` of library crate `alloc` lists 3 module(s) as `unproved`: `alloc-unproved`, `object-unproved`, `vec-unproved`. (`library/alloc/BUILD.bazel:11`) The `BUILD.bazel` of library crate `core` lists 4 module(s) as `unproved`: `any-outline-unproved`, `mem-unproved`, `object-unproved`, `slice-disjoint-unproved`. (`library/core/BUILD.bazel:11`)</details>
- No list of axioms was captured; the build writes one only when the crate's rule allows axioms. [S64, G2]
- One build proves every function that its crate's rule covers, or none. [G3]

#### What it does not tell you

- Whether the contract asks for what you wanted: nothing checks that. [G4]
- What happens in one run: its values, time and memory. [G5]
- Anything about code outside this crate. [G6]

<details>
<summary>Show evidence</summary>

Command: `bazel build --color=no --curses=no --noshow_progress --keep_going --build_event_json_file=/home/builder/evidence/corpus/verdicts/bep.json //examples/chunks:chunks //examples/chunks/tests:tests //examples/exprc:exprc //examples/exprc/cli:cli //examples/ray_tracer/avx2/machine:machine //examples/ray_tracer/avx2/width:width //examples/ray_tracer/avx512/machine:machine //examples/ray_tracer/avx512/wi…`. Exit status: 1. Captured in: `verdicts/bep.json` (sha256 `baefcea4370e`, redacted copy). [S64]

</details>

</details>

### What Rattle's authors say about its guarantees

- "Rattle is not security audited, so it should not be used for deployment or verification of untrusted or malicious code." (`README.md:6`) [Q1]
- "AnTT and Rattle both have known holes, and there may be more." (`README.md:72`) [Q2]

<details>
<summary>Show 4 more</summary>

- "Our proofs end at a model of x86 and Linux, whose match with the real ones is tested, not proved." (`README.md:74`) [Q3]
- "Its kernel and elaborator are new, and no person has read the kernel line by line." (`rattle/docs/THREAT_MODEL.md:21`) [Q4]
- "Proofs are about MIR, so a bug in lowering source to MIR or in reading a contract means that we verify the wrong program or statement." (`rattle/docs/THREAT_MODEL.md:22`) [Q5]
- "A verified program can still abort by running out of a resource, such as stack, heap or threads, and the backend's theorem allows a stack overflow at any call." (`rattle/docs/THREAT_MODEL.md:15`) [Q6]

</details>

## 4. Where to look

- rad2v read 180 calls in the workspace's own functions, besides 3 macro(s) and 89 value(s) built by a constructor: 93 inside one crate; 2 from one of the workspace's crates to another; 77 to Rattle's library; 8 ambiguous, with the candidates listed. [R401]

<details>
<summary>Review prompts: 2</summary>

- Review: `expr-free` is public and has no clause, of its own or from its trait: what does it promise its callers? (rule D01) (`examples/exprc/src/expr.rt:75`) [R399]
- Review: `parse-parse` is public and has no clause, of its own or from its trait: what does it promise its callers? (rule D01) (`examples/exprc/cli/src/parse.rt:9`) [R400]

</details>

<details>
<summary>Ambiguous calls: 8</summary>

- Ambiguous call: `evaluate::visit` calls `cast_unsigned`, which 16 functions could be; the candidates are listed in the `.rad2v`, and a process may miss steps after it. [R126]
- Ambiguous call: `expr::Expr::eval` calls `cast_unsigned`, which 16 functions could be; the candidates are listed in the `.rad2v`, and a process may miss steps after it. [R175]
- Ambiguous call: `interpret` calls `to_string`, which 3 functions could be; the candidates are listed in the `.rad2v`, and a process may miss steps after it. [R200]
- Ambiguous call: `interpret` calls `push`, which 11 functions could be; the candidates are listed in the `.rad2v`, and a process may miss steps after it. [R201]
- Ambiguous call: `parse::parse` calls `len`, which 104 functions could be; the candidates are listed in the `.rad2v`, and a process may miss steps after it. [R336]
- Ambiguous call: `parse::number` calls `ok`, which 1 functions could be; the candidates are listed in the `.rad2v`, and a process may miss steps after it. [R386]
- Ambiguous call: `parse::number` calls `parse`, which 1 functions could be; the candidates are listed in the `.rad2v`, and a process may miss steps after it. [R387]
- Ambiguous call: `parse::number` calls `ok`, which 1 functions could be; the candidates are listed in the `.rad2v`, and a process may miss steps after it. [R388]

</details>

## 5. How to read this

- The story, top-down, says what the system does and walks each process part by part; the parts view gives each function's features, contract, calls and ends as tables. [G8]
- Every sentence and row ends with fact ids: A author's comment, C clause, M mark, D definition, S status, F function, K crate, R derived by a rule, X control (the body's code), V value or data flow, G a rule of rad2v, Q a quote of Rattle's authors about the tool. The fact index lists them. [G9]
- A feature says where its words come from: template (a fixed pattern on the fact's content), author's words (a comment, which nothing checks), model-worded (a language model's wording, checked for ids and contradictions), or original. [G10]
- Conditions, values and expressions from the source are quoted as code, never paraphrased. A value known only at run time is said to be so. [G11]
- Proved? is the function's status: `verdict` means its crate's verdict build succeeded. Code facts (X, V) say what the body does; the proof says the body meets the contract. The Proof tab says it in plain words: what was checked, what that means for each function and what is not claimed, what the proof rests on, and what it does not tell you. [G12]
- rad2v infers no types and does not track aliases, fields, references or flow between functions; an ambiguous call may hide steps. [G13]

## Appendix A. Definitions

#### The authors' other notes on the project

"The instructions that the compiler uses, and their bytes. Contracts see each as the model's own." (`examples/exprc/src/assembler.rt:4`) (author's words) [A3]

"The executable file." (`examples/exprc/src/elf.rt:4`) (author's words) [A4]

"Code that leaves an expression's value in `rax`." (`examples/exprc/src/evaluate.rt:4`) (author's words) [A5]

"The language." (`examples/exprc/src/expr.rt:4`) (author's words) [A6]

"A compiler from expressions to Linux programs for x86. The theorem is the contract of `compile`. A contract can't call a function `f`, so it names `twin.f`, which the contract of `f` ties to what `f` returns." (`examples/exprc/src/lib.rt:4`) (author's words) [A7]

"Makes a Linux program of code that computes a number. The program prints the number." (`examples/exprc/src/link.rt:4`) (author's words) [A8]

"This example is a compiler from a small expression language to x86 Linux executables, written in Rattle and proven correct against our formal model of x86 processors. …" (`examples/exprc/README.md:3`) (author's words) [A9]

"Short names for the model's instructions, and what it means to encode one." (`examples/exprc/specs/Assembler.antt:4`) (author's words) [A32]

"What Linux should find in the file." (`examples/exprc/specs/Elf.antt:4`) (author's words) [A33]

"The list of work in `evaluate`." (`examples/exprc/specs/Evaluate.antt:4`) (author's words) [A34]

"What a piece of code does to a process, on the model of x86 and Linux." (`examples/exprc/specs/Machine.antt:4`) (author's words) [A35]

"Signed numbers, and their text." (`examples/exprc/specs/Numbers.antt:4`) (author's words) [A36]

"What it means for a file to print a text, on the model of x86 and Linux." (`examples/exprc/specs/Process.antt:4`) (author's words) [A37]

"Names for what functions return. Each function's contract ties it to its twin." (`examples/exprc/specs/Twins.antt:4`) (author's words) [A38]

#### The types that the authors describe

<details>
<summary>2 types</summary>

`Instr` (`examples/exprc/src/assembler.rt:38`): "The destination comes first." (author's words) [A39]

- `Instr.JumpIf`: "The offset counts from the end of the jump." (author's words) [A40]

`Expr` (`examples/exprc/src/expr.rt:26`): "It has no `Drop`, since a derived one would recurse. Use it up, or give it to `free`." (author's words) [A41]

</details>

<details>
<summary>66 definitions that the contracts use</summary>

#### `EncodesAll` (`examples/exprc/specs/Assembler.antt:85`)

```antt
abbrev pub EncodesAll : (bytes : List ℕ) → List Instr → Type 0
EncodesAll bytes [] = bytes ≡ []
EncodesAll bytes (instr ∷ rest) =
    (first : List ℕ) × (later : List ℕ) × (bytes ≡ first ++ later)
    × Encodes first instr
    × EncodesAll later rest
```

#### `Encodes` (`examples/exprc/specs/Assembler.antt:81`)

```antt
pub record Encodes (bytes : List ℕ) (instr : Instr) : Type 0 where
  pub decodes : (cpu : CpuModel) → Decodes cpu (as_bytes bytes) instr
  pub size : HasSize instr (length bytes)
```

Author's comment: "In 64-bit mode, every processor's decoder reads these bytes as this instruction." [A25, D2]

#### `alu` (`examples/exprc/specs/Assembler.antt:44`)

```antt
abbrev pub alu : AluOp → (dst src : Gpr) → Instr
alu op dst src = Instr.arithmetic (
    Arithmetic.alu op Size.b64
      (Ndd.inPlace (RmwOperands.reg (Reg.low dst) (RegMemImm.reg (Reg.low src)))) FlagEffect.set)
```

#### `jump_if` (`examples/exprc/specs/Assembler.antt:68`)

```antt
abbrev pub jump_if : Cond → (offset : ℤ) → Instr
jump_if cond offset = Instr.branch (Branch.jcc cond Size16Up.b64 (bits offset))
```

#### `mov_imm` (`examples/exprc/specs/Assembler.antt:31`)

```antt
abbrev pub mov_imm : (dst : Gpr) (value : ℕ) → Instr
mov_imm dst value =
    Instr.move
      (Move.mov Size.b64 (TwoOperands.reg (Reg.low dst) (RegMemImm.imm (Bits.ofNat 64 value))))
```

#### `as_bytes` (`examples/exprc/specs/Process.antt:65`)

```antt
abbrev pub as_bytes : List Nat → List Byte
as_bytes = List.map (Bits.ofNat 8)
```

#### `bytes_of` (`examples/exprc/specs/Assembler.antt:92`)

```antt
abbrev pub bytes_of : (width value : ℕ) → List Byte
bytes_of width value = Bits.toBytes (Bits.ofNat (8 * width) value)
```

#### `Prints` (`examples/exprc/specs/Process.antt:104`)

```antt
abbrev pub Prints : (executable text : List Nat) → Type 0
Prints executable text =
    (host : Host) (launch : Launch)
    → Ready host launch
    → Correct x86Isa host Allocator.any Scope-alone writes_succeed (file executable) launch
        λ _ trace status. Wrote text trace × (status ≡ exited 0)
```

Author's comment: "If writes succeed, every fair run prints the text, does nothing else and exits with zero." [A23, D24]

In words: for every `host` of `Host`, every `launch` of `Launch`, if `Ready host launch` holds, then `Correct x86Isa host Allocator.any Scope-alone writes_succeed (file executable) launch λ _ trace status. Wrote text trace × (status ≡ exited 0)` holds. [D24]

#### `interpret` (`examples/exprc/specs/Twins.antt:32`)

```antt
abbrev pub interpret : Expr → List ℕ
interpret e = line (eval e)
```

#### `Fits` (`examples/exprc/specs/Elf.antt:52`)

```antt
abbrev pub Fits : (file_size stack_size : ℕ) → Type 0
Fits file_size stack_size =
    (stack_size % elf-PAGE ≡ 0)
    × (8 * file_size < stack_size)
    × (elf-BASE + file_size + stack_size ≤ elf-STACK_TOP)
```

Author's comment: "The stack is whole pages, has a word for each byte of the file, and starts after the file ends." [A42, D9]

In words: `stack_size % elf-PAGE` is `0`, and `8 * file_size` is less than `stack_size`, and `elf-BASE + file_size + stack_size` is at most `elf-STACK_TOP`. [D9]

#### `Parses` (`examples/exprc/specs/Elf.antt:58`)

```antt
abbrev pub Parses : (executable : List ℕ) (stack_size : ℕ) → Type 0
Parses executable stack_size =
    Elf.parse (file executable) ≡ some (image (length executable) stack_size)
```

In words: `Elf.parse (file executable)` is `some (image (length executable) stack_size)`. [D10]

#### `SetsRax` (`examples/exprc/specs/Machine.antt:139`)

```antt
abbrev pub SetsRax : (code : Code) (depth : ℕ) (result : (before : State) → U64) → Type 0
SetsRax code depth result =
    Triple (λ _. Unit {0}) code depth
      λ before after.
        (rax after ≡ result before) × (after.stack ≡ before.stack) × (after.trace ≡ before.trace)
```

Author's comment: "The code keeps the stack, and makes no system call." [A29, D17]

#### `rax` (`examples/exprc/specs/Machine.antt:68`)

```antt
abbrev pub rax : State → U64
rax s = value s Gpr.rax
```

#### `rcx` (`examples/exprc/specs/Machine.antt:71`)

```antt
abbrev pub rcx : State → U64
rcx s = value s Gpr.rcx
```

#### `BinOp-eval` (`examples/exprc/specs/Twins.antt:19`)

```antt
abbrev pub BinOp-eval : BinOp → U64 → U64 → U64
BinOp-eval Add x y = x + y
BinOp-eval Sub x y = x - y
BinOp-eval Mul x y = x * y
BinOp-eval And x y = x &&& y
BinOp-eval Or x y = x ||| y
BinOp-eval Xor x y = x ^^^ y
```

#### `Computes` (`examples/exprc/specs/Machine.antt:146`)

```antt
abbrev pub Computes : Code → U64 → Type 0
Computes code value = SetsRax code (length code) λ _. value
```

Author's comment: "It needs at most a word of stack for each of its bytes." [A14, D12]

#### `eval` (`examples/exprc/specs/Twins.antt:27`)

```antt
abbrev pub eval : Expr → U64
eval (Const n) = bits n
eval (Un op e) = UnOp-eval op (eval e)
eval (Bin op left right) = BinOp-eval op (eval left) (eval right)
```

#### `UnOp-eval` (`examples/exprc/specs/Twins.antt:15`)

```antt
abbrev pub UnOp-eval : UnOp → U64 → U64
UnOp-eval Neg x = BitVec.neg x
UnOp-eval Not x = ~~~ x
```

#### `DoesAll` (`examples/exprc/specs/Evaluate.antt:21`)

```antt
abbrev pub DoesAll : Code → List Task → Type 0
DoesAll code [] = code ≡ []
DoesAll code (task ∷ sooner) =
    (first : Code) × (last : Code) × (code ≡ first ++ last) × DoesAll first sooner × Does last task
```

Author's comment: "The last task's code comes first." [A27, D14]

#### `nodes` (`examples/exprc/specs/Evaluate.antt:26`)

```antt
abbrev pub nodes : Expr → ℕ
nodes (Const _) = 1
nodes (Un _ e) = nodes e + 1
nodes (Bin _ left right) = nodes left + nodes right + 1
```

#### `turns` (`examples/exprc/specs/Evaluate.antt:32`)

```antt
abbrev pub turns : List Task → ℕ
turns [] = 0
turns (Visit e ∷ rest) = 4 * nodes e + turns rest
turns (Emit _ ∷ rest) = 1 + turns rest
```

Author's comment: "A bound on the turns of the loop that they take." [A28, D16]

#### `slot` (`examples/exprc/specs/Machine.antt:83`)

```antt
abbrev pub slot : ℕ → U64
slot = Bits.ofNat 64
```

#### `Exits` (`examples/exprc/specs/Machine.antt:131`)

```antt
abbrev pub Exits : Code → (status : ℕ) → Type 0
Exits code status =
    (x : Setting) (rest : Code) (before : State) (start : Process)
    → IsAt x start (code ++ rest) before.registers before.stack before.trace
    → Total x86Isa x.setup.config linux writes_succeed start
        λ _ trace ended. (trace ≡ before.trace) × (ended ≡ exited status)
```

Author's comment: "The code ends the process, and adds nothing to the trace." [A31, D36]

In words: for every `x` of `Setting`, every `rest` of `Code`, every `before` of `State`, every `start` of `Process`, if `IsAt x start (code ++ rest) before.registers before.stack before.trace` holds, then `Total x86Isa x.setup.config linux writes_succeed start λ _ trace ended. (trace ≡ before.trace) × (ended ≡ exited status)` holds. [D36]

#### `State` (`examples/exprc/specs/Machine.antt:57`)

```antt
pub record State : Type 0 where
  pub registers : Registers
  -- The top comes first.
  pub stack : List U64
  -- Its system calls so far
  pub trace : Tra
```

#### `Triple` (`examples/exprc/specs/Machine.antt:119`)

```antt
abbrev pub Triple :
    (Pre : State → Type 0) (code : Code) (depth : ℕ) (Post : (before after : State) → Type 0)
    → Type 0
Triple Pre code depth Post =
    (x : Setting) (rest : Code) (before : State) (start : Process)
    → IsAt x start (code ++ rest) before.registers before.stack before.trace
    → Pre before
    → length before.stack + depth ≤ length x.file
    → Reaches x.setup.config writes_succeed start λ end.
      (after : State) × IsAt x end rest after.registers after.stack after.trace × Post before after
```

Author's comment: "A total Hoare triple, for code in the file that needs `depth` words of stack." [A18, D28]

In words: for every `x` of `Setting`, every `rest` of `Code`, every `before` of `State`, every `start` of `Process`, if `IsAt x start (code ++ rest) before.registers before.stack before.trace` holds, then if `Pre before` holds, then if `length before.stack + depth` is at most `length x.file`, then `Reaches x.setup.config writes_succeed start λ end. (after : State) × IsAt x end rest after.registers after.stack after.trace × Post before after` holds. [D28]

#### `is_negative` (`examples/exprc/specs/Machine.antt:80`)

```antt
abbrev pub is_negative : U64 → Bool
is_negative = Bits.msb
```

#### `value` (`examples/exprc/specs/Machine.antt:65`)

```antt
abbrev pub value : State → Gpr → U64
value s r = get s.registers r
```

#### `line` (`examples/exprc/specs/Numbers.antt:22`)

```antt
abbrev pub line : U64 → List ℕ
line x = decimal x ++ [ 10 ]
```

Author's comment: "The number, and a line feed." [A24, D26]

#### `Wrote` (`examples/exprc/specs/Process.antt:88`)

```antt
abbrev pub Wrote : (text : List Nat) → Trace → Type 0
Wrote text trace =
    (List.all trace (is_write (1 # 64)) ≡ true) × (output (1 # 64) trace ≡ as_bytes text)
```

Author's comment: "The trace has only writes to standard output, of this text." [A30, D29]

#### `low_bytes` (`examples/exprc/specs/Machine.antt:86`)

```antt
abbrev pub low_bytes : List U64 → List ℕ
low_bytes = map λ x. unsigned x % 256
```

#### `unsigned` (`examples/exprc/specs/Machine.antt:77`)

```antt
abbrev pub unsigned : U64 → ℕ
unsigned = Bits.toNat
```

#### `digit` (`library/core/specs/Numbers/Decimal.antt:21`)

```antt
abbrev pub digit : ℕ → ℕ
digit n = 48 + n
```

#### `rbx` (`examples/exprc/specs/Machine.antt:74`)

```antt
abbrev pub rbx : State → U64
rbx s = value s Gpr.rbx
```

#### `decimal` (`examples/exprc/specs/Numbers.antt:18`)

```antt
abbrev pub decimal : U64 → List ℕ
decimal x = of_integer (signed 64 (Bits.toNat x))
```

#### `slots` (`examples/exprc/specs/Machine.antt:89`)

```antt
abbrev pub slots : List ℕ → List U64
slots = map slot
```

#### `HasSize` (`examples/exprc/specs/Assembler.antt:74`)

```antt
abbrev pub HasSize : Instr → ℕ → Type 0
HasSize (Instr.move _) size = (1 ≤ size) × (size ≤ 10)
HasSize (Instr.stack _) size = size ≡ 1
HasSize (Instr.branch _) size = size ≡ 2
HasSize _ size = (1 ≤ size) × (size ≤ 4)
```

#### `bits` (`examples/exprc/specs/Numbers.antt:15`)

```antt
abbrev pub bits : ℤ → U64
bits n = Bits.ofNat 64 (unsigned 64 n)
```

Author's comment: "An integer in two's complement." [A43, D42]

#### `Ready` (`examples/exprc/specs/Process.antt:96`)

```antt
pub record Ready (host : Host) (launch : Launch) : Type 0 where
  pub settings_valid : Settings.valid host.settings ≡ true
  pub launch_valid : Launch-valid launch ≡ true
  pub may_write : Passes launch.seccomp Sysno.write
  pub may_exit : Passes launch.seccomp Sysno.exit_group
  pub output_open : 1 ∈ launch.descriptors
```

Author's comment: "What is assumed of Linux, and of how the program is started." [A44, D43]

#### `exited` (`examples/exprc/specs/Process.antt:92`)

```antt
abbrev pub exited : Nat → ExitStatus
exited status = ExitStatus.exited (Bits.ofNat 8 status)
```

#### `file` (`examples/exprc/specs/Process.antt:68`)

```antt
unfoldable pub file : (bytes : List Nat) → File
file bytes = File-ofList (as_bytes bytes)
```

#### `writes_succeed` (`examples/exprc/specs/Process.antt:73`)

```antt
abbrev pub writes_succeed : World interface (Unit {0})
writes_succeed = record {
  Initial = λ _ w. w ≡ tt;
  input = λ w _. w;
  describes = λ _ _. writes (1 # 64);
  Replies = λ _ i q a _.
      writes (1 # 64) q ≡ true
      → (moved_nothing (Event.reply i q a) ≡ false) × (raised_signal (Event.reply i q a) ≡ none);
  willReply = λ _ _. writes (1 # 64);
  Samples = λ w _ _ _ w'. w' ≡ w;
  Moves = λ _ _ _ _. ⊥;
  willMove = λ _ _. false;
}
```

Author's comment: "Each write to standard output gets a reply, which takes at least one byte and raises no signal. The world never acts by itself, and covers no other call." [A45, D45]

#### `image` (`examples/exprc/specs/Elf.antt:19`)

```antt
unfoldable pub image : (file_size stack_size : ℕ) → Elf
image file_size stack_size = record {
  kind = Elf.Kind.exec;
  entry = elf-BASE + elf-HEADERS;
  segments = [
    record {
      addr = elf-BASE;
      memSize = file_size;
      offset = 0;
      fileSize = file_size;
      readable = true;
      writable = false;
      executable = true;
    },
    record {
      addr = elf-STACK_TOP - stack_size;
      memSize = stack_size;
      offset = 0;
      fileSize = 0;
      readable = true;
      writable = true;
      executable = false;
    },
  ];
  alignments = [ elf-PAGE, elf-PAGE ];
  phdr = elf-BASE + elf-FILE_HEADER;
  phnum = 2;
  emptySegments = [];
  executableStack = false;
  interpreter = none;
}
```

Author's comment: "The whole file is code, and the stack lies above it." [A26, D40]

#### `Code` (`examples/exprc/specs/Machine.antt:29`)

```antt
abbrev pub Code : Type 0
Code = List ℕ
```

#### `Does` (`examples/exprc/specs/Evaluate.antt:16`)

```antt
abbrev pub Does : Code → Task → Type 0
Does code (Emit instr) = Encodes code instr
Does code (Visit e) = Computes code (eval e)
```

#### `Task` (`examples/exprc/specs/Evaluate.antt:13`)

```antt
abbrev pub Task : Type 0
Task = evaluate-Task Instr
```

#### `IsAt` (`examples/exprc/specs/Machine.antt:104`)

```antt
pub record IsAt (x : Setting) (process : Process) (code : Code) (registers : Registers)
    (stack : List U64) (trace : Trace) : Type 0 where
  pub user : UserRegs
  pub memory : ℕ → ℕ
  pub is_ready : IsReady x.setup process user memory
  pub earlier : Code
  pub ends_file : x.file ≡ earlier ++ code
  pub rip : user.rip ≡ Bits.ofNat 64 (elf-BASE + length earlier)
  pub gpr : user.gpr ≡ registers
  pub has_file : HasFile memory x.file
  pub has_stack : HasStack memory stack
  pub stack_fits : length stack ≤ length x.file
  pub traced : process.trace ≡ trace
```

Author's comment: "The process's only thread is about to run `code`, which ends the file." [A46, D49]

#### `Setting` (`examples/exprc/specs/Machine.antt:43`)

```antt
pub record Setting : Type 0 where
  pub setup : Setup
  pub file : Code
  pub fits : elf-BASE + 9 * length file < elf-STACK_TOP
  pub laid_out : setup.permissions ≡ layout (length file)
  pub may_write : Passes (Linux.task setup.kernel 0).seccomp Sysno.write
  pub may_exit : Passes (Linux.task setup.kernel 0).seccomp Sysno.exit_group
  pub has_output : IsInherited setup.kernel 1
```

Author's comment: "What is fixed during a run." [A47, D50]

#### `Registers` (`examples/exprc/specs/Machine.antt:32`)

```antt
abbrev pub Registers : Type 0
Registers = Table Gpr U64
```

#### `Trace` (`examples/exprc/specs/Process.antt:59`)

```antt
abbrev pub Trace : Type 0
Trace = List (Event interface)
```

#### `pointer` (`examples/exprc/specs/Machine.antt:54`)

```antt
unfoldable pub pointer : (stack : List U64) → U64
pointer stack = Bits.ofNat 64 (elf-STACK_TOP - 8 * length stack)
```

#### `is_write` (`examples/exprc/specs/Process.antt:38`)

```antt
unfoldable pub is_write : (fd : U64) → Event interface → Bool
is_write fd (Event.request _ q) = writes fd q
is_write fd (Event.reply _ q _) = writes fd q
is_write _ _ = false
```

#### `output` (`examples/exprc/specs/Process.antt:62`)

```antt
unfoldable pub output : (fd : U64) → Trace → List Byte
output fd trace = List.flatMap (bytes_written fd) trace
```

#### `of_integer` (`library/core/specs/Numbers/Decimal.antt:33`)

```antt
abbrev pub of_integer : ℤ → List ℕ
of_integer (pos n) = of_natural n
of_integer (negsuc n) = minus ∷ of_natural (suc n)
```

#### `signed` (`library/core/specs/Numbers/Int.antt:72`)

```antt
abbrev pub signed : (bits : ℕ) → ℕ → ℤ
signed bits n = cond (ltb n (2 ^ (bits - 1))) (pos n) (difference n (2 ^ bits))
```

#### `unsigned` (`library/core/specs/Numbers/Int.antt:69`)

```antt
abbrev pub unsigned : (bits : ℕ) → ℤ → ℕ
unsigned bits n = modulo n (2 ^ bits)
```

Author's comment: "In two's complement." [A48, D58]

#### `Passes` (`examples/exprc/specs/Process.antt:30`)

```antt
abbrev pub Passes : SeccompFilter → Sysno → Type 0
Passes filter call = (args : List U64) → filter (Sysno.number call) args ≡ none
```

Author's comment: "The filter lets the call through, whatever its arguments." [A49, D59]

In words: for every `args` of `List U64`, `filter (Sysno.number call) args` is `none`. [D59]

#### `moved_nothing` (`examples/exprc/specs/Process.antt:44`)

```antt
unfoldable pub moved_nothing : Event interface → Bool
moved_nothing (Event.reply _ (Request.syscall _ _ _) a) = a.result == 0 # 64 || isErrno a.result
moved_nothing _ = false
```

Author's comment: "A call returns zero or an error." [A50, D60]

#### `raised_signal` (`examples/exprc/specs/Process.antt:48`)

```antt
unfoldable pub raised_signal : Event interface → Option Signo
raised_signal (Event.reply _ (Request.syscall _ _ _) a) = a.signal
raised_signal _ = none
```

#### `writes` (`examples/exprc/specs/Process.antt:34`)

```antt
unfoldable pub writes : (fd : U64) → Request → Bool
writes fd (Request.syscall Sysno.write (Arg.value file ∷ Arg.input (_ ∷ _) ∷ _) _) = file == fd
writes _ _ = false
```

Author's comment: "A `write` of at least one byte." [A51, D62]

#### `HasFile` (`examples/exprc/specs/Machine.antt:94`)

```antt
abbrev pub HasFile : (memory : ℕ → ℕ) → Code → Type 0
HasFile memory file =
    (index byte : ℕ) → get? file index ≡ some byte → memory (elf-BASE + index) ≡ byte % 256
```

In words: for every `index`, `byte` of `ℕ`, if `get? file index` is `some byte`, then `memory (elf-BASE + index)` is `byte % 256`. [D63]

#### `HasStack` (`examples/exprc/specs/Machine.antt:98`)

```antt
abbrev pub HasStack : (memory : ℕ → ℕ) → List U64 → Type 0
HasStack _ [] = Unit {0}
HasStack memory (top ∷ rest) =
    (load_bytes memory 8 (unsigned (pointer (top ∷ rest))) ≡ unsigned top) × HasStack memory rest
```

#### `layout` (`examples/exprc/specs/Machine.antt:36`)

```antt
unfoldable pub layout : (file_size address : ℕ) → Permission
layout size address =
    cond (leb elf-BASE address && ltb address (elf-BASE + size)) Permission.executable (
      cond (leb (elf-STACK_TOP - 8 * size) address && ltb address elf-STACK_TOP) Permission.writable
        Permission.unmapped)
```

Author's comment: "The file, and a stack with a word for each of its bytes." [A52, D65]

#### `bytes_written` (`examples/exprc/specs/Process.antt:53`)

```antt
unfoldable pub bytes_written : (fd : U64) → Event interface → List Byte
bytes_written fd
      (Event.reply _ (Request.syscall Sysno.write (Arg.value file ∷ Arg.input contents ∷ _) _) a) =
    if file == fd && ! isErrno a.result then List.take (Bits.toNat a.result) contents else []
bytes_written _ _ = []
```

Author's comment: "The bytes that a reply says were taken from a buffer." [A53, D66]

#### `minus` (`library/core/specs/Numbers/Decimal.antt:18`)

```antt
abbrev pub minus : ℕ
minus = 45
```

#### `of_natural` (`library/core/specs/Numbers/Decimal.antt:30`)

```antt
abbrev pub of_natural : ℕ → List ℕ
of_natural n = digits_within n n
```

#### `digits_within` (`library/core/specs/Numbers/Decimal.antt:26`)

```antt
abbrev pub digits_within : (fuel n : ℕ) → List ℕ
digits_within zero n = [ digit n ]
digits_within (suc fuel) n = cond (ltb n 10) [] (digits_within fuel (n / 10)) ++ [ digit (n % 10) ]
```

</details>

## Appendix B. Fact index

| Id | Kind | Template | Source or evidence |
|---|---|---|---|
| A1 | comment | `comment.module` | `examples/exprc/cli/src/main.rt:4` |
| A2 | comment | `comment.module` | `examples/exprc/cli/src/parse.rt:4` |
| A3 | comment | `comment.module` | `examples/exprc/src/assembler.rt:4` |
| A4 | comment | `comment.module` | `examples/exprc/src/elf.rt:4` |
| A5 | comment | `comment.module` | `examples/exprc/src/evaluate.rt:4` |
| A6 | comment | `comment.module` | `examples/exprc/src/expr.rt:4` |
| A7 | comment | `comment.module` | `examples/exprc/src/lib.rt:4` |
| A8 | comment | `comment.module` | `examples/exprc/src/link.rt:4` |
| A9 | comment | `comment.readme` | `examples/exprc/README.md:3` |
| A10 | comment | `comment.item` | `examples/exprc/src/assembler.rt:141` |
| A11 | comment | `comment.item` | `examples/exprc/src/assembler.rt:186` |
| A12 | comment | `comment.item` | `examples/exprc/src/elf.rt:28` |
| A13 | comment | `comment.item` | `examples/exprc/src/elf.rt:82` |
| A14 | comment | `comment.definition` | `examples/exprc/specs/Machine.antt:145` |
| A15 | comment | `comment.item` | `examples/exprc/src/evaluate.rt:36` |
| A16 | comment | `comment.item` | `examples/exprc/src/expr.rt:61` |
| A17 | comment | `comment.item` | `examples/exprc/src/lib.rt:24` |
| A18 | comment | `comment.definition` | `examples/exprc/specs/Machine.antt:118` |
| A19 | comment | `comment.item` | `examples/exprc/src/link.rt:104` |
| A20 | comment | `comment.item` | `examples/exprc/src/link.rt:165` |
| A21 | comment | `comment.item` | `examples/exprc/cli/src/main.rt:52` |
| A22 | comment | `comment.item` | `examples/exprc/cli/src/parse.rt:33` |
| A23 | comment | `comment.definition` | `examples/exprc/specs/Process.antt:103` |
| A24 | comment | `comment.definition` | `examples/exprc/specs/Numbers.antt:21` |
| A25 | comment | `comment.definition` | `examples/exprc/specs/Assembler.antt:80` |
| A26 | comment | `comment.definition` | `examples/exprc/specs/Elf.antt:18` |
| A27 | comment | `comment.definition` | `examples/exprc/specs/Evaluate.antt:20` |
| A28 | comment | `comment.definition` | `examples/exprc/specs/Evaluate.antt:31` |
| A29 | comment | `comment.definition` | `examples/exprc/specs/Machine.antt:138` |
| A30 | comment | `comment.definition` | `examples/exprc/specs/Process.antt:87` |
| A31 | comment | `comment.definition` | `examples/exprc/specs/Machine.antt:130` |
| A32 | comment | `comment.file` | `examples/exprc/specs/Assembler.antt:4` |
| A33 | comment | `comment.file` | `examples/exprc/specs/Elf.antt:4` |
| A34 | comment | `comment.file` | `examples/exprc/specs/Evaluate.antt:4` |
| A35 | comment | `comment.file` | `examples/exprc/specs/Machine.antt:4` |
| A36 | comment | `comment.file` | `examples/exprc/specs/Numbers.antt:4` |
| A37 | comment | `comment.file` | `examples/exprc/specs/Process.antt:4` |
| A38 | comment | `comment.file` | `examples/exprc/specs/Twins.antt:4` |
| A39 | comment | `comment.item` | `examples/exprc/src/assembler.rt:37` |
| A40 | comment | `comment.member` | `examples/exprc/src/assembler.rt:50` |
| A41 | comment | `comment.item` | `examples/exprc/src/expr.rt:25` |
| A42 | comment | `comment.definition` | `examples/exprc/specs/Elf.antt:51` |
| A43 | comment | `comment.definition` | `examples/exprc/specs/Numbers.antt:14` |
| A44 | comment | `comment.definition` | `examples/exprc/specs/Process.antt:95` |
| A45 | comment | `comment.definition` | `examples/exprc/specs/Process.antt:71` |
| A46 | comment | `comment.definition` | `examples/exprc/specs/Machine.antt:103` |
| A47 | comment | `comment.definition` | `examples/exprc/specs/Machine.antt:42` |
| A48 | comment | `comment.definition` | `library/core/specs/Numbers/Int.antt:68` |
| A49 | comment | `comment.definition` | `examples/exprc/specs/Process.antt:29` |
| A50 | comment | `comment.definition` | `examples/exprc/specs/Process.antt:43` |
| A51 | comment | `comment.definition` | `examples/exprc/specs/Process.antt:33` |
| A52 | comment | `comment.definition` | `examples/exprc/specs/Machine.antt:35` |
| A53 | comment | `comment.definition` | `examples/exprc/specs/Process.antt:52` |
| C1 | contract | `clause.ensures` | `examples/exprc/src/assembler.rt:103` |
| C2 | contract | `clause.ensures` | `examples/exprc/src/assembler.rt:114` |
| C3 | contract | `clause.ensures` | `examples/exprc/src/assembler.rt:143` |
| C4 | contract | `clause.ensures` | `examples/exprc/src/assembler.rt:158` |
| C5 | contract | `clause.ensures` | `examples/exprc/src/assembler.rt:174` |
| C6 | contract | `clause.requires` | `examples/exprc/src/assembler.rt:188` |
| C7 | contract | `clause.ensures` | `examples/exprc/src/assembler.rt:189` |
| C8 | contract | `clause.ensures` | `examples/exprc/src/assembler.rt:195` |
| C9 | contract | `clause.ensures` | `examples/exprc/src/assembler.rt:201` |
| C10 | contract | `clause.ensures` | `examples/exprc/src/elf.rt:30` |
| C11 | contract | `clause.requires` | `examples/exprc/src/elf.rt:53` |
| C12 | contract | `clause.ensures` | `examples/exprc/src/elf.rt:54` |
| C13 | contract | `clause.ensures` | `examples/exprc/src/elf.rt:55` |
| C14 | contract | `clause.ensures` | `examples/exprc/src/elf.rt:84` |
| C15 | contract | `clause.ensures` | `examples/exprc/src/evaluate.rt:17` |
| C16 | contract | `clause.ensures` | `examples/exprc/src/evaluate.rt:38` |
| C17 | contract | `clause.ensures` | `examples/exprc/src/evaluate.rt:43` |
| C18 | contract | `clause.ensures` | `examples/exprc/src/evaluate.rt:62` |
| C19 | contract | `clause.ensures` | `examples/exprc/src/evaluate.rt:75` |
| C20 | contract | `clause.ensures` | `examples/exprc/src/expr.rt:36` |
| C21 | contract | `clause.ensures` | `examples/exprc/src/expr.rt:47` |
| C22 | contract | `clause.ensures` | `examples/exprc/src/expr.rt:63` |
| C23 | contract | `clause.ensures` | `examples/exprc/src/lib.rt:26` |
| C24 | contract | `clause.ensures` | `examples/exprc/src/lib.rt:34` |
| C25 | contract | `clause.ensures` | `examples/exprc/src/link.rt:25` |
| C26 | contract | `clause.ensures` | `examples/exprc/src/link.rt:37` |
| C27 | contract | `clause.ensures` | `examples/exprc/src/link.rt:49` |
| C28 | contract | `clause.ensures` | `examples/exprc/src/link.rt:55` |
| C29 | contract | `clause.ensures` | `examples/exprc/src/link.rt:61` |
| C30 | contract | `clause.ensures` | `examples/exprc/src/link.rt:75` |
| C31 | contract | `clause.ensures` | `examples/exprc/src/link.rt:83` |
| C32 | contract | `clause.ensures` | `examples/exprc/src/link.rt:96` |
| C33 | contract | `clause.ensures` | `examples/exprc/src/link.rt:106` |
| C34 | contract | `clause.ensures` | `examples/exprc/src/link.rt:114` |
| C35 | contract | `clause.ensures` | `examples/exprc/src/link.rt:134` |
| C36 | contract | `clause.ensures` | `examples/exprc/src/link.rt:135` |
| C37 | contract | `clause.ghost` | `examples/exprc/src/link.rt:146` |
| C38 | contract | `clause.ghost` | `examples/exprc/src/link.rt:147` |
| C39 | contract | `clause.ghost` | `examples/exprc/src/link.rt:148` |
| C40 | contract | `clause.requires` | `examples/exprc/src/link.rt:149` |
| C41 | contract | `clause.requires` | `examples/exprc/src/link.rt:150` |
| C42 | contract | `clause.requires` | `examples/exprc/src/link.rt:154` |
| C43 | contract | `clause.ensures` | `examples/exprc/src/link.rt:157` |
| C44 | contract | `clause.ensures` | `examples/exprc/src/link.rt:158` |
| C45 | contract | `clause.ghost` | `examples/exprc/src/link.rt:170` |
| C46 | contract | `clause.ghost` | `examples/exprc/src/link.rt:171` |
| C47 | contract | `clause.ghost` | `examples/exprc/src/link.rt:172` |
| C48 | contract | `clause.ghost` | `examples/exprc/src/link.rt:173` |
| C49 | contract | `clause.ghost` | `examples/exprc/src/link.rt:174` |
| C50 | contract | `clause.requires` | `examples/exprc/src/link.rt:175` |
| C51 | contract | `clause.requires` | `examples/exprc/src/link.rt:176` |
| C52 | contract | `clause.requires` | `examples/exprc/src/link.rt:184` |
| C53 | contract | `clause.ensures` | `examples/exprc/src/link.rt:189` |
| C54 | contract | `clause.always io` | `library/std/src/io.rt:90` |
| C55 | contract | `clause.always io` | `library/std/src/io.rt:109` |
| M1 | contract | `crate_mark.total` | `examples/exprc/src/lib.rt` |
| M2 | contract | `contract.nothing` | `examples/exprc/src/expr.rt:75` |
| M3 | contract | `mark.unconfined` | `examples/exprc/cli/src/main.rt:20` |
| M4 | contract | `mark.unconfined` | `examples/exprc/cli/src/main.rt:39` |
| M5 | contract | `mark.unconfined` | `examples/exprc/cli/src/main.rt:53` |
| M6 | contract | `contract.nothing` | `examples/exprc/cli/src/parse.rt:9` |
| M7 | contract | `contract.nothing` | `examples/exprc/cli/src/parse.rt:34` |
| M8 | contract | `contract.nothing` | `examples/exprc/cli/src/parse.rt:56` |
| M9 | contract | `contract.nothing` | `examples/exprc/cli/src/parse.rt:60` |
| M10 | contract | `contract.nothing` | `examples/exprc/cli/src/parse.rt:68` |
| M11 | contract | `contract.nothing` | `examples/exprc/cli/src/parse.rt:80` |
| M12 | contract | `contract.nothing` | `examples/exprc/cli/src/parse.rt:84` |
| M13 | contract | `library.unproved` | `library/alloc/BUILD.bazel:11` |
| M14 | contract | `library.unproved` | `library/core/BUILD.bazel:11` |
| M15 | contract | `library.unproved` | `library/std/BUILD.bazel:12` |
| D1 | contract | `definition` | `examples/exprc/specs/Assembler.antt:85` |
| D2 | contract | `definition` | `examples/exprc/specs/Assembler.antt:81` |
| D3 | contract | `definition` | `examples/exprc/specs/Assembler.antt:31` |
| D4 | contract | `definition` | `examples/exprc/specs/Assembler.antt:44` |
| D5 | contract | `definition` | `examples/exprc/specs/Assembler.antt:68` |
| D6 | contract | `definition.logic` | `../x86-model/x86/antt/X86/State/Regs.antt:44` |
| D7 | contract | `definition` | `examples/exprc/specs/Process.antt:65` |
| D8 | contract | `definition` | `examples/exprc/specs/Assembler.antt:92` |
| D9 | contract | `definition` | `examples/exprc/specs/Elf.antt:52` |
| D10 | contract | `definition` | `examples/exprc/specs/Elf.antt:58` |
| D11 | contract | `definition.logic` | `../x86-model/x86/antt/X86/Std/List.antt:183` |
| D12 | contract | `definition` | `examples/exprc/specs/Machine.antt:146` |
| D13 | contract | `definition` | `examples/exprc/specs/Twins.antt:27` |
| D14 | contract | `definition` | `examples/exprc/specs/Evaluate.antt:21` |
| D15 | contract | `definition` | `examples/exprc/specs/Evaluate.antt:26` |
| D16 | contract | `definition` | `examples/exprc/specs/Evaluate.antt:32` |
| D17 | contract | `definition` | `examples/exprc/specs/Machine.antt:139` |
| D18 | contract | `definition` | `examples/exprc/specs/Machine.antt:68` |
| D19 | contract | `definition` | `examples/exprc/specs/Twins.antt:15` |
| D20 | contract | `definition` | `examples/exprc/specs/Machine.antt:71` |
| D21 | contract | `definition` | `examples/exprc/specs/Twins.antt:19` |
| D22 | contract | `definition` | `examples/exprc/specs/Machine.antt:83` |
| D23 | contract | `definition` | `examples/exprc/specs/Twins.antt:32` |
| D24 | contract | `definition` | `examples/exprc/specs/Process.antt:104` |
| D25 | contract | `definition.logic` | `../x86-model/x86-user/antt/X86User/Machine/Interface.antt:7` |
| D26 | contract | `definition` | `examples/exprc/specs/Numbers.antt:22` |
| D27 | contract | `definition` | `examples/exprc/specs/Machine.antt:65` |
| D28 | contract | `definition` | `examples/exprc/specs/Machine.antt:119` |
| D29 | contract | `definition` | `examples/exprc/specs/Process.antt:88` |
| D30 | contract | `definition` | `examples/exprc/specs/Numbers.antt:18` |
| D31 | contract | `definition` | `examples/exprc/specs/Machine.antt:89` |
| D32 | contract | `definition` | `library/core/specs/Numbers/Decimal.antt:21` |
| D33 | contract | `definition` | `examples/exprc/specs/Machine.antt:74` |
| D34 | contract | `definition` | `examples/exprc/specs/Machine.antt:77` |
| D35 | contract | `definition` | `examples/exprc/specs/Machine.antt:86` |
| D36 | contract | `definition` | `examples/exprc/specs/Machine.antt:131` |
| D37 | contract | `definition` | `examples/exprc/specs/Machine.antt:57` |
| D38 | contract | `definition` | `examples/exprc/specs/Machine.antt:80` |
| D39 | contract | `definition` | `examples/exprc/specs/Process.antt:68` |
| D40 | contract | `definition` | `examples/exprc/specs/Elf.antt:19` |
| D41 | contract | `definition` | `examples/exprc/specs/Assembler.antt:74` |
| D42 | contract | `definition` | `examples/exprc/specs/Numbers.antt:15` |
| D43 | contract | `definition` | `examples/exprc/specs/Process.antt:96` |
| D44 | contract | `definition` | `examples/exprc/specs/Process.antt:92` |
| D45 | contract | `definition` | `examples/exprc/specs/Process.antt:73` |
| D46 | contract | `definition` | `examples/exprc/specs/Machine.antt:29` |
| D47 | contract | `definition` | `examples/exprc/specs/Evaluate.antt:16` |
| D48 | contract | `definition` | `examples/exprc/specs/Evaluate.antt:13` |
| D49 | contract | `definition` | `examples/exprc/specs/Machine.antt:104` |
| D50 | contract | `definition` | `examples/exprc/specs/Machine.antt:43` |
| D51 | contract | `definition` | `examples/exprc/specs/Machine.antt:32` |
| D52 | contract | `definition` | `examples/exprc/specs/Process.antt:59` |
| D53 | contract | `definition` | `examples/exprc/specs/Machine.antt:54` |
| D54 | contract | `definition` | `examples/exprc/specs/Process.antt:38` |
| D55 | contract | `definition` | `examples/exprc/specs/Process.antt:62` |
| D56 | contract | `definition` | `library/core/specs/Numbers/Decimal.antt:33` |
| D57 | contract | `definition` | `library/core/specs/Numbers/Int.antt:72` |
| D58 | contract | `definition` | `library/core/specs/Numbers/Int.antt:69` |
| D59 | contract | `definition` | `examples/exprc/specs/Process.antt:30` |
| D60 | contract | `definition` | `examples/exprc/specs/Process.antt:44` |
| D61 | contract | `definition` | `examples/exprc/specs/Process.antt:48` |
| D62 | contract | `definition` | `examples/exprc/specs/Process.antt:34` |
| D63 | contract | `definition` | `examples/exprc/specs/Machine.antt:94` |
| D64 | contract | `definition` | `examples/exprc/specs/Machine.antt:98` |
| D65 | contract | `definition` | `examples/exprc/specs/Machine.antt:36` |
| D66 | contract | `definition` | `examples/exprc/specs/Process.antt:53` |
| D67 | contract | `definition` | `library/core/specs/Numbers/Decimal.antt:18` |
| D68 | contract | `definition` | `library/core/specs/Numbers/Decimal.antt:30` |
| D69 | contract | `definition` | `library/core/specs/Numbers/Decimal.antt:26` |
| S1 | status | `status.verdict` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S2 | status | `status.verdict` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S3 | status | `status.verdict` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S4 | status | `status.verdict` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S5 | status | `status.verdict` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S6 | status | `status.verdict` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S7 | status | `status.verdict` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S8 | status | `status.verdict` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S9 | status | `status.verdict` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S10 | status | `status.verdict` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S11 | status | `status.verdict` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S12 | status | `status.verdict` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S13 | status | `status.verdict` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S14 | status | `status.verdict` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S15 | status | `status.verdict` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S16 | status | `status.verdict` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S17 | status | `status.verdict` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S18 | status | `status.verdict` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S19 | status | `status.verdict` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S20 | status | `status.verdict` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S21 | status | `status.verdict` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S22 | status | `status.verdict` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S23 | status | `status.verdict` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S24 | status | `status.verdict` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S25 | status | `status.verdict` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S26 | status | `status.verdict` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S27 | status | `status.verdict` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S28 | status | `status.verdict` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S29 | status | `status.verdict` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S30 | status | `status.verdict` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S31 | status | `status.verdict` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S32 | status | `status.verdict` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S33 | status | `status.verdict` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S34 | status | `status.verdict` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S35 | status | `status.verdict` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S36 | status | `status.verdict` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S37 | status | `status.verdict` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S38 | status | `status.verdict` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S39 | status | `status.verdict` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S40 | status | `status.verdict` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S41 | status | `status.verdict` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S42 | status | `crate_status.library-verdict.part` | `library:alloc/bep.json`, sha256 `3245195495b4` |
| S43 | status | `status.library-verdict` |  |
| S44 | status | `status.library-verdict` |  |
| S45 | status | `status.library-verdict` |  |
| S46 | status | `crate_status.library-verdict.part` | `library:core/bep.json`, sha256 `5e311aa1be16` |
| S47 | status | `status.library-verdict` |  |
| S48 | status | `status.library-verdict` |  |
| S49 | status | `status.library-verdict` |  |
| S50 | status | `status.library-verdict` |  |
| S51 | status | `status.library-verdict` |  |
| S52 | status | `status.library-verdict` |  |
| S53 | status | `status.library-verdict` |  |
| S54 | status | `status.library-verdict` |  |
| S55 | status | `status.library-verdict` |  |
| S56 | status | `status.library-verdict` |  |
| S57 | status | `status.library-verdict` |  |
| S58 | status | `crate_status.library-verdict.part` | `library:std/bep.json`, sha256 `d088cd01de6f` |
| S59 | status | `status.library-verdict` |  |
| S60 | status | `status.library-verdict` |  |
| S61 | status | `status.library-verdict` |  |
| S62 | status | `status.library-verdict` |  |
| S63 | status | `status.library-verdict` |  |
| S64 | status | `crate_status.success` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S65 | status | `crate_status.success` | `verdicts/bep.json`, sha256 `baefcea4370e`, redacted copy |
| S66 | status | `outside.crate` |  |
| S67 | status | `outside.crate` |  |
| S68 | status | `outside.crate` |  |
| F1 | derived | `function.where` | `examples/exprc/src/assembler.rt:102` |
| F2 | derived | `function.where` | `examples/exprc/src/assembler.rt:113` |
| F3 | derived | `function.where` | `examples/exprc/src/assembler.rt:142` |
| F4 | derived | `function.where` | `examples/exprc/src/assembler.rt:157` |
| F5 | derived | `function.where` | `examples/exprc/src/assembler.rt:173` |
| F6 | derived | `function.where` | `examples/exprc/src/assembler.rt:187` |
| F7 | derived | `function.where` | `examples/exprc/src/assembler.rt:194` |
| F8 | derived | `function.where` | `examples/exprc/src/assembler.rt:200` |
| F9 | derived | `function.where` | `examples/exprc/src/elf.rt:29` |
| F10 | derived | `function.where` | `examples/exprc/src/elf.rt:52` |
| F11 | derived | `function.where` | `examples/exprc/src/elf.rt:83` |
| F12 | derived | `function.where` | `examples/exprc/src/evaluate.rt:16` |
| F13 | derived | `function.where` | `examples/exprc/src/evaluate.rt:37` |
| F14 | derived | `function.where` | `examples/exprc/src/evaluate.rt:61` |
| F15 | derived | `function.where` | `examples/exprc/src/evaluate.rt:74` |
| F16 | derived | `function.where` | `examples/exprc/src/expr.rt:35` |
| F17 | derived | `function.where` | `examples/exprc/src/expr.rt:46` |
| F18 | derived | `function.where` | `examples/exprc/src/expr.rt:62` |
| F19 | derived | `function.where` | `examples/exprc/src/expr.rt:75` |
| F20 | derived | `function.where` | `examples/exprc/src/lib.rt:25` |
| F21 | derived | `function.where` | `examples/exprc/src/lib.rt:33` |
| F22 | derived | `function.where` | `examples/exprc/src/link.rt:24` |
| F23 | derived | `function.where` | `examples/exprc/src/link.rt:36` |
| F24 | derived | `function.where` | `examples/exprc/src/link.rt:48` |
| F25 | derived | `function.where` | `examples/exprc/src/link.rt:60` |
| F26 | derived | `function.where` | `examples/exprc/src/link.rt:74` |
| F27 | derived | `function.where` | `examples/exprc/src/link.rt:95` |
| F28 | derived | `function.where` | `examples/exprc/src/link.rt:105` |
| F29 | derived | `function.where` | `examples/exprc/src/link.rt:133` |
| F30 | derived | `function.where` | `examples/exprc/src/link.rt:142` |
| F31 | derived | `function.where` | `examples/exprc/src/link.rt:166` |
| F32 | derived | `function.where` | `examples/exprc/cli/src/main.rt:20` |
| F33 | derived | `function.where` | `examples/exprc/cli/src/main.rt:39` |
| F34 | derived | `function.where` | `examples/exprc/cli/src/main.rt:53` |
| F35 | derived | `function.where` | `examples/exprc/cli/src/parse.rt:9` |
| F36 | derived | `function.where` | `examples/exprc/cli/src/parse.rt:34` |
| F37 | derived | `function.where` | `examples/exprc/cli/src/parse.rt:56` |
| F38 | derived | `function.where` | `examples/exprc/cli/src/parse.rt:60` |
| F39 | derived | `function.where` | `examples/exprc/cli/src/parse.rt:68` |
| F40 | derived | `function.where` | `examples/exprc/cli/src/parse.rt:80` |
| F41 | derived | `function.where` | `examples/exprc/cli/src/parse.rt:84` |
| K1 | derived | `workspace.crate` | `examples/exprc/cli/BUILD.bazel` |
| K2 | derived | `workspace.crate` | `examples/exprc/BUILD.bazel` |
| R1 | derived | `call.resolved` | `examples/exprc/src/assembler.rt:105` |
| R2 | derived | `call.resolved` | `examples/exprc/src/assembler.rt:107` |
| R3 | derived | `claim.functional` |  |
| R4 | derived | `behavior.total` |  |
| R5 | derived | `io.confined` |  |
| R6 | derived | `call.other` | `examples/exprc/src/assembler.rt:117` |
| R7 | derived | `call.resolved` | `examples/exprc/src/assembler.rt:117` |
| R8 | derived | `call.resolved` | `examples/exprc/src/assembler.rt:120` |
| R9 | derived | `call.resolved` | `examples/exprc/src/assembler.rt:120` |
| R10 | derived | `call.resolved` | `examples/exprc/src/assembler.rt:120` |
| R11 | derived | `call.other` | `examples/exprc/src/assembler.rt:122` |
| R12 | derived | `call.resolved` | `examples/exprc/src/assembler.rt:122` |
| R13 | derived | `call.other` | `examples/exprc/src/assembler.rt:123` |
| R14 | derived | `call.resolved` | `examples/exprc/src/assembler.rt:123` |
| R15 | derived | `call.resolved` | `examples/exprc/src/assembler.rt:123` |
| R16 | derived | `call.resolved` | `examples/exprc/src/assembler.rt:123` |
| R17 | derived | `call.other` | `examples/exprc/src/assembler.rt:124` |
| R18 | derived | `call.resolved` | `examples/exprc/src/assembler.rt:124` |
| R19 | derived | `call.resolved` | `examples/exprc/src/assembler.rt:124` |
| R20 | derived | `call.resolved` | `examples/exprc/src/assembler.rt:124` |
| R21 | derived | `call.other` | `examples/exprc/src/assembler.rt:125` |
| R22 | derived | `call.resolved` | `examples/exprc/src/assembler.rt:125` |
| R23 | derived | `call.other` | `examples/exprc/src/assembler.rt:126` |
| R24 | derived | `call.resolved` | `examples/exprc/src/assembler.rt:126` |
| R25 | derived | `call.resolved` | `examples/exprc/src/assembler.rt:130` |
| R26 | derived | `call.resolved` | `examples/exprc/src/assembler.rt:130` |
| R27 | derived | `call.resolved` | `examples/exprc/src/assembler.rt:130` |
| R28 | derived | `call.other` | `examples/exprc/src/assembler.rt:132` |
| R29 | derived | `call.resolved` | `examples/exprc/src/assembler.rt:132` |
| R30 | derived | `call.resolved` | `examples/exprc/src/assembler.rt:132` |
| R31 | derived | `call.resolved` | `examples/exprc/src/assembler.rt:132` |
| R32 | derived | `call.other` | `examples/exprc/src/assembler.rt:133` |
| R33 | derived | `call.resolved` | `examples/exprc/src/assembler.rt:133` |
| R34 | derived | `call.resolved` | `examples/exprc/src/assembler.rt:133` |
| R35 | derived | `call.resolved` | `examples/exprc/src/assembler.rt:133` |
| R36 | derived | `call.resolved` | `examples/exprc/src/assembler.rt:133` |
| R37 | derived | `call.other` | `examples/exprc/src/assembler.rt:134` |
| R38 | derived | `call.resolved` | `examples/exprc/src/assembler.rt:134` |
| R39 | derived | `call.resolved` | `examples/exprc/src/assembler.rt:134` |
| R40 | derived | `call.other` | `examples/exprc/src/assembler.rt:135` |
| R41 | derived | `call.resolved` | `examples/exprc/src/assembler.rt:135` |
| R42 | derived | `call.resolved` | `examples/exprc/src/assembler.rt:135` |
| R43 | derived | `call.other` | `examples/exprc/src/assembler.rt:136` |
| R44 | derived | `call.resolved` | `examples/exprc/src/assembler.rt:136` |
| R45 | derived | `call.resolved` | `examples/exprc/src/assembler.rt:137` |
| R46 | derived | `claim.functional` |  |
| R47 | derived | `behavior.total` |  |
| R48 | derived | `io.confined` |  |
| R49 | derived | `call.resolved` | `examples/exprc/src/assembler.rt:149` |
| R50 | derived | `call.resolved` | `examples/exprc/src/assembler.rt:149` |
| R51 | derived | `call.resolved` | `examples/exprc/src/assembler.rt:149` |
| R52 | derived | `call.resolved` | `examples/exprc/src/assembler.rt:150` |
| R53 | derived | `call.resolved` | `examples/exprc/src/assembler.rt:152` |
| R54 | derived | `call.resolved` | `examples/exprc/src/assembler.rt:152` |
| R55 | derived | `call.resolved` | `examples/exprc/src/assembler.rt:153` |
| R56 | derived | `claim.functional` |  |
| R57 | derived | `behavior.total` |  |
| R58 | derived | `io.confined` |  |
| R59 | derived | `call.resolved` | `examples/exprc/src/assembler.rt:170` |
| R60 | derived | `call.resolved` | `examples/exprc/src/assembler.rt:170` |
| R61 | derived | `call.resolved` | `examples/exprc/src/assembler.rt:170` |
| R62 | derived | `call.resolved` | `examples/exprc/src/assembler.rt:170` |
| R63 | derived | `claim.functional` |  |
| R64 | derived | `behavior.total` |  |
| R65 | derived | `io.confined` |  |
| R66 | derived | `call.resolved` | `examples/exprc/src/assembler.rt:180` |
| R67 | derived | `call.resolved` | `examples/exprc/src/assembler.rt:181` |
| R68 | derived | `call.resolved` | `examples/exprc/src/assembler.rt:183` |
| R69 | derived | `call.resolved` | `examples/exprc/src/assembler.rt:183` |
| R70 | derived | `claim.functional` |  |
| R71 | derived | `behavior.total` |  |
| R72 | derived | `io.confined` |  |
| R73 | derived | `claim.functional` |  |
| R74 | derived | `behavior.total` |  |
| R75 | derived | `io.confined` |  |
| R76 | derived | `claim.functional` |  |
| R77 | derived | `behavior.total` |  |
| R78 | derived | `io.confined` |  |
| R79 | derived | `call.resolved` | `examples/exprc/src/assembler.rt:207` |
| R80 | derived | `claim.functional` |  |
| R81 | derived | `behavior.total` |  |
| R82 | derived | `io.confined` |  |
| R83 | derived | `call.resolved` | `examples/exprc/src/elf.rt:37` |
| R84 | derived | `call.resolved` | `examples/exprc/src/elf.rt:38` |
| R85 | derived | `call.resolved` | `examples/exprc/src/elf.rt:40` |
| R86 | derived | `call.resolved` | `examples/exprc/src/elf.rt:44` |
| R87 | derived | `call.resolved` | `examples/exprc/src/elf.rt:47` |
| R88 | derived | `call.resolved` | `examples/exprc/src/elf.rt:48` |
| R89 | derived | `claim.functional` |  |
| R90 | derived | `behavior.total` |  |
| R91 | derived | `io.confined` |  |
| R92 | derived | `call.other` | `examples/exprc/src/elf.rt:60` |
| R93 | derived | `call.resolved` | `examples/exprc/src/elf.rt:61` |
| R94 | derived | `call.resolved` | `examples/exprc/src/elf.rt:63` |
| R95 | derived | `call.resolved` | `examples/exprc/src/elf.rt:65` |
| R96 | derived | `call.resolved` | `examples/exprc/src/elf.rt:66` |
| R97 | derived | `call.resolved` | `examples/exprc/src/elf.rt:68` |
| R98 | derived | `call.resolved` | `examples/exprc/src/elf.rt:71` |
| R99 | derived | `call.resolved` | `examples/exprc/src/elf.rt:72` |
| R100 | derived | `call.resolved` | `examples/exprc/src/elf.rt:73` |
| R101 | derived | `call.resolved` | `examples/exprc/src/elf.rt:74` |
| R102 | derived | `claim.functional` |  |
| R103 | derived | `behavior.total` |  |
| R104 | derived | `io.confined` |  |
| R105 | derived | `call.resolved` | `examples/exprc/src/elf.rt:90` |
| R106 | derived | `claim.functional` |  |
| R107 | derived | `behavior.total` |  |
| R108 | derived | `io.confined` |  |
| R109 | derived | `call.resolved` | `examples/exprc/src/evaluate.rt:19` |
| R110 | derived | `call.other` | `examples/exprc/src/evaluate.rt:20` |
| R111 | derived | `call.other` | `examples/exprc/src/evaluate.rt:20` |
| R112 | derived | `call.other` | `examples/exprc/src/evaluate.rt:21` |
| R113 | derived | `call.resolved` | `examples/exprc/src/evaluate.rt:21` |
| R114 | derived | `call.other` | `examples/exprc/src/evaluate.rt:23` |
| R115 | derived | `call.resolved` | `examples/exprc/src/evaluate.rt:23` |
| R116 | derived | `call.other` | `examples/exprc/src/evaluate.rt:24` |
| R117 | derived | `call.resolved` | `examples/exprc/src/evaluate.rt:24` |
| R118 | derived | `call.resolved` | `examples/exprc/src/evaluate.rt:27` |
| R119 | derived | `claim.functional` |  |
| R120 | derived | `behavior.total` |  |
| R121 | derived | `io.confined` |  |
| R122 | derived | `call.other` | `examples/exprc/src/evaluate.rt:46` |
| R123 | derived | `call.resolved` | `examples/exprc/src/evaluate.rt:46` |
| R124 | derived | `call.other` | `examples/exprc/src/evaluate.rt:46` |
| R125 | derived | `call.other` | `examples/exprc/src/evaluate.rt:46` |
| R126 | derived | `call.ambiguous` | `examples/exprc/src/evaluate.rt:46` |
| R127 | derived | `call.other` | `examples/exprc/src/evaluate.rt:47` |
| R128 | derived | `call.resolved` | `examples/exprc/src/evaluate.rt:48` |
| R129 | derived | `call.other` | `examples/exprc/src/evaluate.rt:48` |
| R130 | derived | `call.resolved` | `examples/exprc/src/evaluate.rt:48` |
| R131 | derived | `call.resolved` | `examples/exprc/src/evaluate.rt:49` |
| R132 | derived | `call.other` | `examples/exprc/src/evaluate.rt:49` |
| R133 | derived | `call.other` | `examples/exprc/src/evaluate.rt:51` |
| R134 | derived | `call.resolved` | `examples/exprc/src/evaluate.rt:52` |
| R135 | derived | `call.other` | `examples/exprc/src/evaluate.rt:52` |
| R136 | derived | `call.resolved` | `examples/exprc/src/evaluate.rt:52` |
| R137 | derived | `call.resolved` | `examples/exprc/src/evaluate.rt:53` |
| R138 | derived | `call.other` | `examples/exprc/src/evaluate.rt:53` |
| R139 | derived | `call.other` | `examples/exprc/src/evaluate.rt:53` |
| R140 | derived | `call.resolved` | `examples/exprc/src/evaluate.rt:54` |
| R141 | derived | `call.other` | `examples/exprc/src/evaluate.rt:54` |
| R142 | derived | `call.resolved` | `examples/exprc/src/evaluate.rt:55` |
| R143 | derived | `call.other` | `examples/exprc/src/evaluate.rt:55` |
| R144 | derived | `call.other` | `examples/exprc/src/evaluate.rt:55` |
| R145 | derived | `call.resolved` | `examples/exprc/src/evaluate.rt:56` |
| R146 | derived | `call.other` | `examples/exprc/src/evaluate.rt:56` |
| R147 | derived | `claim.functional` |  |
| R148 | derived | `behavior.total` |  |
| R149 | derived | `io.confined` |  |
| R150 | derived | `call.other` | `examples/exprc/src/evaluate.rt:69` |
| R151 | derived | `call.other` | `examples/exprc/src/evaluate.rt:70` |
| R152 | derived | `claim.functional` |  |
| R153 | derived | `behavior.total` |  |
| R154 | derived | `io.confined` |  |
| R155 | derived | `call.other` | `examples/exprc/src/evaluate.rt:82` |
| R156 | derived | `call.other` | `examples/exprc/src/evaluate.rt:83` |
| R157 | derived | `call.other` | `examples/exprc/src/evaluate.rt:84` |
| R158 | derived | `call.other` | `examples/exprc/src/evaluate.rt:85` |
| R159 | derived | `call.other` | `examples/exprc/src/evaluate.rt:86` |
| R160 | derived | `call.other` | `examples/exprc/src/evaluate.rt:87` |
| R161 | derived | `claim.functional` |  |
| R162 | derived | `behavior.total` |  |
| R163 | derived | `io.confined` |  |
| R164 | derived | `call.resolved` | `examples/exprc/src/expr.rt:39` |
| R165 | derived | `claim.functional` |  |
| R166 | derived | `behavior.total` |  |
| R167 | derived | `io.confined` |  |
| R168 | derived | `call.resolved` | `examples/exprc/src/expr.rt:50` |
| R169 | derived | `call.resolved` | `examples/exprc/src/expr.rt:51` |
| R170 | derived | `call.resolved` | `examples/exprc/src/expr.rt:52` |
| R171 | derived | `claim.functional` |  |
| R172 | derived | `behavior.total` |  |
| R173 | derived | `io.confined` |  |
| R174 | derived | `call.other` | `examples/exprc/src/expr.rt:66` |
| R175 | derived | `call.ambiguous` | `examples/exprc/src/expr.rt:66` |
| R176 | derived | `call.other` | `examples/exprc/src/expr.rt:67` |
| R177 | derived | `call.resolved` | `examples/exprc/src/expr.rt:67` |
| R178 | derived | `call.resolved` | `examples/exprc/src/expr.rt:67` |
| R179 | derived | `call.other` | `examples/exprc/src/expr.rt:68` |
| R180 | derived | `call.resolved` | `examples/exprc/src/expr.rt:68` |
| R181 | derived | `call.resolved` | `examples/exprc/src/expr.rt:68` |
| R182 | derived | `call.resolved` | `examples/exprc/src/expr.rt:68` |
| R183 | derived | `claim.functional` |  |
| R184 | derived | `behavior.total` |  |
| R185 | derived | `io.confined` |  |
| R186 | derived | `call.other` | `examples/exprc/src/expr.rt:76` |
| R187 | derived | `call.resolved` | `examples/exprc/src/expr.rt:76` |
| R188 | derived | `call.other` | `examples/exprc/src/expr.rt:78` |
| R189 | derived | `call.other` | `examples/exprc/src/expr.rt:79` |
| R190 | derived | `call.resolved` | `examples/exprc/src/expr.rt:79` |
| R191 | derived | `call.other` | `examples/exprc/src/expr.rt:80` |
| R192 | derived | `call.resolved` | `examples/exprc/src/expr.rt:81` |
| R193 | derived | `call.resolved` | `examples/exprc/src/expr.rt:82` |
| R194 | derived | `call.resolved` | `examples/exprc/src/expr.rt:86` |
| R195 | derived | `claim.safe` |  |
| R196 | derived | `behavior.total` |  |
| R197 | derived | `io.confined` |  |
| R198 | derived | `call.resolved` | `examples/exprc/src/lib.rt:28` |
| R199 | derived | `call.resolved` | `examples/exprc/src/lib.rt:28` |
| R200 | derived | `call.ambiguous` | `examples/exprc/src/lib.rt:28` |
| R201 | derived | `call.ambiguous` | `examples/exprc/src/lib.rt:29` |
| R202 | derived | `claim.functional` |  |
| R203 | derived | `behavior.total` |  |
| R204 | derived | `io.confined` |  |
| R205 | derived | `call.resolved` | `examples/exprc/src/lib.rt:36` |
| R206 | derived | `call.resolved` | `examples/exprc/src/lib.rt:36` |
| R207 | derived | `claim.functional` |  |
| R208 | derived | `behavior.total` |  |
| R209 | derived | `io.confined` |  |
| R210 | derived | `call.resolved` | `examples/exprc/src/link.rt:27` |
| R211 | derived | `call.other` | `examples/exprc/src/link.rt:27` |
| R212 | derived | `call.resolved` | `examples/exprc/src/link.rt:28` |
| R213 | derived | `call.resolved` | `examples/exprc/src/link.rt:29` |
| R214 | derived | `call.resolved` | `examples/exprc/src/link.rt:29` |
| R215 | derived | `call.resolved` | `examples/exprc/src/link.rt:30` |
| R216 | derived | `call.resolved` | `examples/exprc/src/link.rt:30` |
| R217 | derived | `call.resolved` | `examples/exprc/src/link.rt:31` |
| R218 | derived | `claim.functional` |  |
| R219 | derived | `behavior.total` |  |
| R220 | derived | `io.confined` |  |
| R221 | derived | `call.resolved` | `examples/exprc/src/link.rt:42` |
| R222 | derived | `call.resolved` | `examples/exprc/src/link.rt:43` |
| R223 | derived | `call.resolved` | `examples/exprc/src/link.rt:43` |
| R224 | derived | `call.resolved` | `examples/exprc/src/link.rt:44` |
| R225 | derived | `call.resolved` | `examples/exprc/src/link.rt:44` |
| R226 | derived | `claim.functional` |  |
| R227 | derived | `behavior.total` |  |
| R228 | derived | `io.confined` |  |
| R229 | derived | `call.resolved` | `examples/exprc/src/link.rt:57` |
| R230 | derived | `call.other` | `examples/exprc/src/link.rt:57` |
| R231 | derived | `call.other` | `examples/exprc/src/link.rt:57` |
| R232 | derived | `claim.functional` |  |
| R233 | derived | `behavior.total` |  |
| R234 | derived | `io.confined` |  |
| R235 | derived | `call.resolved` | `examples/exprc/src/link.rt:67` |
| R236 | derived | `call.other` | `examples/exprc/src/link.rt:67` |
| R237 | derived | `call.resolved` | `examples/exprc/src/link.rt:68` |
| R238 | derived | `call.resolved` | `examples/exprc/src/link.rt:68` |
| R239 | derived | `call.resolved` | `examples/exprc/src/link.rt:68` |
| R240 | derived | `call.other` | `examples/exprc/src/link.rt:68` |
| R241 | derived | `call.resolved` | `examples/exprc/src/link.rt:69` |
| R242 | derived | `call.resolved` | `examples/exprc/src/link.rt:69` |
| R243 | derived | `call.resolved` | `examples/exprc/src/link.rt:69` |
| R244 | derived | `call.resolved` | `examples/exprc/src/link.rt:70` |
| R245 | derived | `call.resolved` | `examples/exprc/src/link.rt:70` |
| R246 | derived | `call.resolved` | `examples/exprc/src/link.rt:70` |
| R247 | derived | `claim.functional` |  |
| R248 | derived | `behavior.total` |  |
| R249 | derived | `io.confined` |  |
| R250 | derived | `call.resolved` | `examples/exprc/src/link.rt:85` |
| R251 | derived | `call.other` | `examples/exprc/src/link.rt:86` |
| R252 | derived | `call.other` | `examples/exprc/src/link.rt:87` |
| R253 | derived | `call.other` | `examples/exprc/src/link.rt:88` |
| R254 | derived | `call.other` | `examples/exprc/src/link.rt:89` |
| R255 | derived | `call.other` | `examples/exprc/src/link.rt:90` |
| R256 | derived | `call.other` | `examples/exprc/src/link.rt:91` |
| R257 | derived | `claim.functional` |  |
| R258 | derived | `behavior.total` |  |
| R259 | derived | `io.confined` |  |
| R260 | derived | `call.resolved` | `examples/exprc/src/link.rt:101` |
| R261 | derived | `call.resolved` | `examples/exprc/src/link.rt:101` |
| R262 | derived | `claim.functional` |  |
| R263 | derived | `behavior.total` |  |
| R264 | derived | `io.confined` |  |
| R265 | derived | `call.resolved` | `examples/exprc/src/link.rt:116` |
| R266 | derived | `call.other` | `examples/exprc/src/link.rt:117` |
| R267 | derived | `call.other` | `examples/exprc/src/link.rt:118` |
| R268 | derived | `call.other` | `examples/exprc/src/link.rt:119` |
| R269 | derived | `call.other` | `examples/exprc/src/link.rt:120` |
| R270 | derived | `call.other` | `examples/exprc/src/link.rt:122` |
| R271 | derived | `call.resolved` | `examples/exprc/src/link.rt:124` |
| R272 | derived | `call.resolved` | `examples/exprc/src/link.rt:124` |
| R273 | derived | `call.resolved` | `examples/exprc/src/link.rt:124` |
| R274 | derived | `call.resolved` | `examples/exprc/src/link.rt:125` |
| R275 | derived | `call.resolved` | `examples/exprc/src/link.rt:125` |
| R276 | derived | `call.other` | `examples/exprc/src/link.rt:126` |
| R277 | derived | `call.other` | `examples/exprc/src/link.rt:127` |
| R278 | derived | `call.other` | `examples/exprc/src/link.rt:128` |
| R279 | derived | `claim.functional` |  |
| R280 | derived | `behavior.total` |  |
| R281 | derived | `io.confined` |  |
| R282 | derived | `call.resolved` | `examples/exprc/src/link.rt:137` |
| R283 | derived | `call.other` | `examples/exprc/src/link.rt:137` |
| R284 | derived | `call.other` | `examples/exprc/src/link.rt:137` |
| R285 | derived | `claim.functional` |  |
| R286 | derived | `behavior.total` |  |
| R287 | derived | `io.confined` |  |
| R288 | derived | `call.resolved` | `examples/exprc/src/link.rt:160` |
| R289 | derived | `call.other` | `examples/exprc/src/link.rt:160` |
| R290 | derived | `call.other` | `examples/exprc/src/link.rt:160` |
| R291 | derived | `call.resolved` | `examples/exprc/src/link.rt:160` |
| R292 | derived | `call.resolved` | `examples/exprc/src/link.rt:161` |
| R293 | derived | `claim.functional` |  |
| R294 | derived | `behavior.total` |  |
| R295 | derived | `io.confined` |  |
| R296 | derived | `call.resolved` | `examples/exprc/src/link.rt:191` |
| R297 | derived | `call.other` | `examples/exprc/src/link.rt:191` |
| R298 | derived | `call.resolved` | `examples/exprc/src/link.rt:192` |
| R299 | derived | `call.resolved` | `examples/exprc/src/link.rt:193` |
| R300 | derived | `call.other` | `examples/exprc/src/link.rt:193` |
| R301 | derived | `claim.functional` |  |
| R302 | derived | `behavior.total` |  |
| R303 | derived | `io.confined` |  |
| R304 | derived | `call.other` | `examples/exprc/cli/src/main.rt:22` |
| R305 | derived | `call.resolved` | `examples/exprc/cli/src/main.rt:22` |
| R306 | derived | `call.other` | `examples/exprc/cli/src/main.rt:25` |
| R307 | derived | `call.resolved` | `examples/exprc/cli/src/main.rt:25` |
| R308 | derived | `call.resolved` | `examples/exprc/cli/src/main.rt:26` |
| R309 | derived | `call.resolved` | `examples/exprc/cli/src/main.rt:27` |
| R310 | derived | `call.resolved` | `examples/exprc/cli/src/main.rt:33` |
| R311 | derived | `call.resolved` | `examples/exprc/cli/src/main.rt:33` |
| R312 | derived | `call.other` | `examples/exprc/cli/src/main.rt:34` |
| R313 | derived | `call.other` | `examples/exprc/cli/src/main.rt:35` |
| R314 | derived | `claim.safe` |  |
| R315 | derived | `behavior.may-panic-may-not-end` |  |
| R316 | derived | `io.unconfined` |  |
| R317 | derived | `call.resolved` | `examples/exprc/cli/src/main.rt:41` |
| R318 | derived | `call.resolved` | `examples/exprc/cli/src/main.rt:44` |
| R319 | derived | `call.other` | `examples/exprc/cli/src/main.rt:46` |
| R320 | derived | `call.resolved` | `examples/exprc/cli/src/main.rt:48` |
| R321 | derived | `claim.safe` |  |
| R322 | derived | `behavior.may-panic-may-not-end` |  |
| R323 | derived | `io.unconfined` |  |
| R324 | derived | `call.resolved` | `examples/exprc/cli/src/main.rt:55` |
| R325 | derived | `call.resolved` | `examples/exprc/cli/src/main.rt:56` |
| R326 | derived | `call.other` | `examples/exprc/cli/src/main.rt:59` |
| R327 | derived | `claim.safe` |  |
| R328 | derived | `behavior.may-panic-may-not-end` |  |
| R329 | derived | `io.unconfined` |  |
| R330 | derived | `call.resolved` | `examples/exprc/cli/src/parse.rt:10` |
| R331 | derived | `call.resolved` | `examples/exprc/cli/src/parse.rt:11` |
| R332 | derived | `call.resolved` | `examples/exprc/cli/src/parse.rt:14` |
| R333 | derived | `call.resolved` | `examples/exprc/cli/src/parse.rt:15` |
| R334 | derived | `call.resolved` | `examples/exprc/cli/src/parse.rt:17` |
| R335 | derived | `call.resolved` | `examples/exprc/cli/src/parse.rt:17` |
| R336 | derived | `call.ambiguous` | `examples/exprc/cli/src/parse.rt:17` |
| R337 | derived | `call.resolved` | `examples/exprc/cli/src/parse.rt:18` |
| R338 | derived | `call.resolved` | `examples/exprc/cli/src/parse.rt:19` |
| R339 | derived | `call.resolved` | `examples/exprc/cli/src/parse.rt:24` |
| R340 | derived | `call.resolved` | `examples/exprc/cli/src/parse.rt:25` |
| R341 | derived | `call.resolved` | `examples/exprc/cli/src/parse.rt:29` |
| R342 | derived | `claim.safe` |  |
| R343 | derived | `behavior.may-panic-may-not-end` |  |
| R344 | derived | `io.confined` |  |
| R345 | derived | `call.other` | `examples/exprc/cli/src/parse.rt:35` |
| R346 | derived | `call.resolved` | `examples/exprc/cli/src/parse.rt:35` |
| R347 | derived | `call.resolved` | `examples/exprc/cli/src/parse.rt:36` |
| R348 | derived | `call.resolved` | `examples/exprc/cli/src/parse.rt:39` |
| R349 | derived | `call.resolved` | `examples/exprc/cli/src/parse.rt:40` |
| R350 | derived | `call.other` | `examples/exprc/cli/src/parse.rt:40` |
| R351 | derived | `call.other` | `examples/exprc/cli/src/parse.rt:41` |
| R352 | derived | `call.resolved` | `examples/exprc/cli/src/parse.rt:41` |
| R353 | derived | `call.resolved` | `examples/exprc/cli/src/parse.rt:42` |
| R354 | derived | `call.resolved` | `examples/exprc/cli/src/parse.rt:45` |
| R355 | derived | `call.resolved` | `examples/exprc/cli/src/parse.rt:46` |
| R356 | derived | `call.resolved` | `examples/exprc/cli/src/parse.rt:47` |
| R357 | derived | `call.other` | `examples/exprc/cli/src/parse.rt:47` |
| R358 | derived | `call.other` | `examples/exprc/cli/src/parse.rt:48` |
| R359 | derived | `call.resolved` | `examples/exprc/cli/src/parse.rt:48` |
| R360 | derived | `call.resolved` | `examples/exprc/cli/src/parse.rt:49` |
| R361 | derived | `call.other` | `examples/exprc/cli/src/parse.rt:49` |
| R362 | derived | `claim.safe` |  |
| R363 | derived | `behavior.may-panic-may-not-end` |  |
| R364 | derived | `io.confined` |  |
| R365 | derived | `call.resolved` | `examples/exprc/cli/src/parse.rt:57` |
| R366 | derived | `call.resolved` | `examples/exprc/cli/src/parse.rt:57` |
| R367 | derived | `call.resolved` | `examples/exprc/cli/src/parse.rt:57` |
| R368 | derived | `claim.safe` |  |
| R369 | derived | `behavior.may-panic-may-not-end` |  |
| R370 | derived | `io.confined` |  |
| R371 | derived | `call.other` | `examples/exprc/cli/src/parse.rt:62` |
| R372 | derived | `call.other` | `examples/exprc/cli/src/parse.rt:63` |
| R373 | derived | `claim.safe` |  |
| R374 | derived | `behavior.may-panic-may-not-end` |  |
| R375 | derived | `io.confined` |  |
| R376 | derived | `call.other` | `examples/exprc/cli/src/parse.rt:70` |
| R377 | derived | `call.other` | `examples/exprc/cli/src/parse.rt:71` |
| R378 | derived | `call.other` | `examples/exprc/cli/src/parse.rt:72` |
| R379 | derived | `call.other` | `examples/exprc/cli/src/parse.rt:73` |
| R380 | derived | `call.other` | `examples/exprc/cli/src/parse.rt:74` |
| R381 | derived | `call.other` | `examples/exprc/cli/src/parse.rt:75` |
| R382 | derived | `claim.safe` |  |
| R383 | derived | `behavior.may-panic-may-not-end` |  |
| R384 | derived | `io.confined` |  |
| R385 | derived | `call.resolved` | `examples/exprc/cli/src/parse.rt:81` |
| R386 | derived | `call.ambiguous.one` | `examples/exprc/cli/src/parse.rt:81` |
| R387 | derived | `call.ambiguous.one` | `examples/exprc/cli/src/parse.rt:81` |
| R388 | derived | `call.ambiguous.one` | `examples/exprc/cli/src/parse.rt:81` |
| R389 | derived | `claim.safe` |  |
| R390 | derived | `behavior.may-panic-may-not-end` |  |
| R391 | derived | `io.confined` |  |
| R392 | derived | `call.other` | `examples/exprc/cli/src/parse.rt:85` |
| R393 | derived | `claim.safe` |  |
| R394 | derived | `behavior.may-panic-may-not-end` |  |
| R395 | derived | `io.confined` |  |
| R396 | derived | `workspace.sections` | `examples/exprc/README.md:11` |
| R397 | derived | `workspace.size` |  |
| R398 | derived | `topdown.processes` |  |
| R399 | derived | `prompt.D01` | `examples/exprc/src/expr.rt:75` |
| R400 | derived | `prompt.D01` | `examples/exprc/cli/src/parse.rt:9` |
| R401 | derived | `workspace.calls` |  |
| X1 | derived | `control.call` | `examples/exprc/src/assembler.rt:105` |
| X2 | derived | `control.call` | `examples/exprc/src/assembler.rt:107` |
| X3 | derived | `control.loop` | `examples/exprc/src/assembler.rt:106` |
| X4 | derived | `control.end` | `examples/exprc/src/assembler.rt:110` |
| X5 | derived | `control.only_ends` | `examples/exprc/src/assembler.rt:102` |
| X6 | derived | `control.call` | `examples/exprc/src/assembler.rt:120` |
| X7 | derived | `control.call` | `examples/exprc/src/assembler.rt:120` |
| X8 | derived | `control.call` | `examples/exprc/src/assembler.rt:120` |
| X9 | derived | `control.call` | `examples/exprc/src/assembler.rt:117` |
| X10 | derived | `control.call` | `examples/exprc/src/assembler.rt:122` |
| X11 | derived | `control.call` | `examples/exprc/src/assembler.rt:123` |
| X12 | derived | `control.call` | `examples/exprc/src/assembler.rt:123` |
| X13 | derived | `control.call` | `examples/exprc/src/assembler.rt:123` |
| X14 | derived | `control.call` | `examples/exprc/src/assembler.rt:124` |
| X15 | derived | `control.call` | `examples/exprc/src/assembler.rt:124` |
| X16 | derived | `control.call` | `examples/exprc/src/assembler.rt:124` |
| X17 | derived | `control.call` | `examples/exprc/src/assembler.rt:125` |
| X18 | derived | `control.call` | `examples/exprc/src/assembler.rt:130` |
| X19 | derived | `control.call` | `examples/exprc/src/assembler.rt:130` |
| X20 | derived | `control.call` | `examples/exprc/src/assembler.rt:130` |
| X21 | derived | `control.call` | `examples/exprc/src/assembler.rt:126` |
| X22 | derived | `control.call` | `examples/exprc/src/assembler.rt:132` |
| X23 | derived | `control.call` | `examples/exprc/src/assembler.rt:132` |
| X24 | derived | `control.call` | `examples/exprc/src/assembler.rt:132` |
| X25 | derived | `control.call` | `examples/exprc/src/assembler.rt:133` |
| X26 | derived | `control.call` | `examples/exprc/src/assembler.rt:133` |
| X27 | derived | `control.call` | `examples/exprc/src/assembler.rt:133` |
| X28 | derived | `control.call` | `examples/exprc/src/assembler.rt:133` |
| X29 | derived | `control.call` | `examples/exprc/src/assembler.rt:134` |
| X30 | derived | `control.call` | `examples/exprc/src/assembler.rt:134` |
| X31 | derived | `control.call` | `examples/exprc/src/assembler.rt:135` |
| X32 | derived | `control.call` | `examples/exprc/src/assembler.rt:135` |
| X33 | derived | `control.call` | `examples/exprc/src/assembler.rt:136` |
| X34 | derived | `control.call` | `examples/exprc/src/assembler.rt:137` |
| X35 | derived | `control.end` | `examples/exprc/src/assembler.rt:117` |
| X36 | derived | `control.end` | `examples/exprc/src/assembler.rt:122` |
| X37 | derived | `control.end` | `examples/exprc/src/assembler.rt:123` |
| X38 | derived | `control.end` | `examples/exprc/src/assembler.rt:124` |
| X39 | derived | `control.end` | `examples/exprc/src/assembler.rt:125` |
| X40 | derived | `control.end` | `examples/exprc/src/assembler.rt:126` |
| X41 | derived | `control.end` | `examples/exprc/src/assembler.rt:132` |
| X42 | derived | `control.end` | `examples/exprc/src/assembler.rt:133` |
| X43 | derived | `control.end` | `examples/exprc/src/assembler.rt:134` |
| X44 | derived | `control.end` | `examples/exprc/src/assembler.rt:135` |
| X45 | derived | `control.end` | `examples/exprc/src/assembler.rt:136` |
| X46 | derived | `control.end` | `examples/exprc/src/assembler.rt:137` |
| X47 | derived | `control.only_ends` | `examples/exprc/src/assembler.rt:113` |
| X48 | derived | `control.call` | `examples/exprc/src/assembler.rt:149` |
| X49 | derived | `control.call` | `examples/exprc/src/assembler.rt:149` |
| X50 | derived | `control.call` | `examples/exprc/src/assembler.rt:149` |
| X51 | derived | `control.call` | `examples/exprc/src/assembler.rt:150` |
| X52 | derived | `control.call` | `examples/exprc/src/assembler.rt:152` |
| X53 | derived | `control.call` | `examples/exprc/src/assembler.rt:152` |
| X54 | derived | `control.call` | `examples/exprc/src/assembler.rt:153` |
| X55 | derived | `control.end` | `examples/exprc/src/assembler.rt:151` |
| X56 | derived | `control.end` | `examples/exprc/src/assembler.rt:154` |
| X57 | derived | `control.only_ends` | `examples/exprc/src/assembler.rt:142` |
| X58 | derived | `control.call` | `examples/exprc/src/assembler.rt:170` |
| X59 | derived | `control.call` | `examples/exprc/src/assembler.rt:170` |
| X60 | derived | `control.call` | `examples/exprc/src/assembler.rt:170` |
| X61 | derived | `control.call` | `examples/exprc/src/assembler.rt:170` |
| X62 | derived | `control.end` | `examples/exprc/src/assembler.rt:171` |
| X63 | derived | `control.only_ends` | `examples/exprc/src/assembler.rt:157` |
| X64 | derived | `control.call` | `examples/exprc/src/assembler.rt:180` |
| X65 | derived | `control.call` | `examples/exprc/src/assembler.rt:181` |
| X66 | derived | `control.call` | `examples/exprc/src/assembler.rt:183` |
| X67 | derived | `control.call` | `examples/exprc/src/assembler.rt:183` |
| X68 | derived | `control.end` | `examples/exprc/src/assembler.rt:184` |
| X69 | derived | `control.only_ends` | `examples/exprc/src/assembler.rt:173` |
| X70 | derived | `control.end` | `examples/exprc/src/assembler.rt:191` |
| X71 | derived | `control.only_ends.no_call` | `examples/exprc/src/assembler.rt:187` |
| X72 | derived | `control.end` | `examples/exprc/src/assembler.rt:197` |
| X73 | derived | `control.only_ends.no_call` | `examples/exprc/src/assembler.rt:194` |
| X74 | derived | `control.call` | `examples/exprc/src/assembler.rt:207` |
| X75 | derived | `control.loop` | `examples/exprc/src/assembler.rt:206` |
| X76 | derived | `control.end` | `examples/exprc/src/assembler.rt:206` |
| X77 | derived | `control.only_ends` | `examples/exprc/src/assembler.rt:200` |
| X78 | derived | `control.call` | `examples/exprc/src/elf.rt:37` |
| X79 | derived | `control.call` | `examples/exprc/src/elf.rt:38` |
| X80 | derived | `control.call` | `examples/exprc/src/elf.rt:40` |
| X81 | derived | `control.call` | `examples/exprc/src/elf.rt:44` |
| X82 | derived | `control.call` | `examples/exprc/src/elf.rt:47` |
| X83 | derived | `control.call` | `examples/exprc/src/elf.rt:48` |
| X84 | derived | `control.end` | `examples/exprc/src/elf.rt:49` |
| X85 | derived | `control.only_ends` | `examples/exprc/src/elf.rt:29` |
| X86 | derived | `control.call` | `examples/exprc/src/elf.rt:60` |
| X87 | derived | `control.call` | `examples/exprc/src/elf.rt:61` |
| X88 | derived | `control.call` | `examples/exprc/src/elf.rt:63` |
| X89 | derived | `control.call` | `examples/exprc/src/elf.rt:65` |
| X90 | derived | `control.call` | `examples/exprc/src/elf.rt:66` |
| X91 | derived | `control.call` | `examples/exprc/src/elf.rt:68` |
| X92 | derived | `control.call` | `examples/exprc/src/elf.rt:71` |
| X93 | derived | `control.call` | `examples/exprc/src/elf.rt:72` |
| X94 | derived | `control.call` | `examples/exprc/src/elf.rt:73` |
| X95 | derived | `control.call` | `examples/exprc/src/elf.rt:74` |
| X96 | derived | `control.end` | `examples/exprc/src/elf.rt:79` |
| X97 | derived | `control.only_ends` | `examples/exprc/src/elf.rt:52` |
| X98 | derived | `control.call` | `examples/exprc/src/elf.rt:90` |
| X99 | derived | `control.loop` | `examples/exprc/src/elf.rt:89` |
| X100 | derived | `control.end` | `examples/exprc/src/elf.rt:89` |
| X101 | derived | `control.only_ends` | `examples/exprc/src/elf.rt:83` |
| X102 | derived | `control.call` | `examples/exprc/src/evaluate.rt:19` |
| X103 | derived | `control.call` | `examples/exprc/src/evaluate.rt:20` |
| X104 | derived | `control.call` | `examples/exprc/src/evaluate.rt:21` |
| X105 | derived | `control.call` | `examples/exprc/src/evaluate.rt:23` |
| X106 | derived | `control.call` | `examples/exprc/src/evaluate.rt:24` |
| X107 | derived | `control.call` | `examples/exprc/src/evaluate.rt:27` |
| X108 | derived | `control.loop` | `examples/exprc/src/evaluate.rt:21` |
| X109 | derived | `control.end` | `examples/exprc/src/evaluate.rt:28` |
| X110 | derived | `control.only_ends` | `examples/exprc/src/evaluate.rt:16` |
| X111 | derived | `control.call` | `examples/exprc/src/evaluate.rt:46` |
| X112 | derived | `control.call` | `examples/exprc/src/evaluate.rt:46` |
| X113 | derived | `control.call` | `examples/exprc/src/evaluate.rt:48` |
| X114 | derived | `control.call` | `examples/exprc/src/evaluate.rt:48` |
| X115 | derived | `control.call` | `examples/exprc/src/evaluate.rt:49` |
| X116 | derived | `control.call` | `examples/exprc/src/evaluate.rt:52` |
| X117 | derived | `control.call` | `examples/exprc/src/evaluate.rt:52` |
| X118 | derived | `control.call` | `examples/exprc/src/evaluate.rt:53` |
| X119 | derived | `control.call` | `examples/exprc/src/evaluate.rt:54` |
| X120 | derived | `control.call` | `examples/exprc/src/evaluate.rt:55` |
| X121 | derived | `control.call` | `examples/exprc/src/evaluate.rt:56` |
| X122 | derived | `control.end` | `examples/exprc/src/evaluate.rt:46` |
| X123 | derived | `control.end` | `examples/exprc/src/evaluate.rt:50` |
| X124 | derived | `control.end` | `examples/exprc/src/evaluate.rt:57` |
| X125 | derived | `control.only_ends` | `examples/exprc/src/evaluate.rt:37` |
| X126 | derived | `control.end` | `examples/exprc/src/evaluate.rt:69` |
| X127 | derived | `control.end` | `examples/exprc/src/evaluate.rt:70` |
| X128 | derived | `control.only_ends.no_call` | `examples/exprc/src/evaluate.rt:61` |
| X129 | derived | `control.end` | `examples/exprc/src/evaluate.rt:82` |
| X130 | derived | `control.end` | `examples/exprc/src/evaluate.rt:83` |
| X131 | derived | `control.end` | `examples/exprc/src/evaluate.rt:84` |
| X132 | derived | `control.end` | `examples/exprc/src/evaluate.rt:85` |
| X133 | derived | `control.end` | `examples/exprc/src/evaluate.rt:86` |
| X134 | derived | `control.end` | `examples/exprc/src/evaluate.rt:87` |
| X135 | derived | `control.only_ends.no_call` | `examples/exprc/src/evaluate.rt:74` |
| X136 | derived | `control.call` | `examples/exprc/src/expr.rt:39` |
| X137 | derived | `control.end` | `examples/exprc/src/expr.rt:39` |
| X138 | derived | `control.end` | `examples/exprc/src/expr.rt:40` |
| X139 | derived | `control.only_ends` | `examples/exprc/src/expr.rt:35` |
| X140 | derived | `control.call` | `examples/exprc/src/expr.rt:50` |
| X141 | derived | `control.call` | `examples/exprc/src/expr.rt:51` |
| X142 | derived | `control.call` | `examples/exprc/src/expr.rt:52` |
| X143 | derived | `control.end` | `examples/exprc/src/expr.rt:50` |
| X144 | derived | `control.end` | `examples/exprc/src/expr.rt:51` |
| X145 | derived | `control.end` | `examples/exprc/src/expr.rt:52` |
| X146 | derived | `control.end` | `examples/exprc/src/expr.rt:53` |
| X147 | derived | `control.end` | `examples/exprc/src/expr.rt:54` |
| X148 | derived | `control.end` | `examples/exprc/src/expr.rt:55` |
| X149 | derived | `control.only_ends` | `examples/exprc/src/expr.rt:46` |
| X150 | derived | `control.call` | `examples/exprc/src/expr.rt:66` |
| X151 | derived | `control.call` | `examples/exprc/src/expr.rt:67` |
| X152 | derived | `control.call` | `examples/exprc/src/expr.rt:67` |
| X153 | derived | `control.call` | `examples/exprc/src/expr.rt:68` |
| X154 | derived | `control.call` | `examples/exprc/src/expr.rt:68` |
| X155 | derived | `control.call` | `examples/exprc/src/expr.rt:68` |
| X156 | derived | `control.end` | `examples/exprc/src/expr.rt:66` |
| X157 | derived | `control.end` | `examples/exprc/src/expr.rt:67` |
| X158 | derived | `control.end` | `examples/exprc/src/expr.rt:68` |
| X159 | derived | `control.only_ends` | `examples/exprc/src/expr.rt:62` |
| X160 | derived | `control.call` | `examples/exprc/src/expr.rt:76` |
| X161 | derived | `control.call` | `examples/exprc/src/expr.rt:79` |
| X162 | derived | `control.call` | `examples/exprc/src/expr.rt:81` |
| X163 | derived | `control.call` | `examples/exprc/src/expr.rt:82` |
| X164 | derived | `control.call` | `examples/exprc/src/expr.rt:86` |
| X165 | derived | `control.loop` | `examples/exprc/src/expr.rt:76` |
| X166 | derived | `control.end` | `examples/exprc/src/expr.rt:87` |
| X167 | derived | `control.only_ends` | `examples/exprc/src/expr.rt:75` |
| X168 | derived | `control.call` | `examples/exprc/src/lib.rt:28` |
| X169 | derived | `control.call` | `examples/exprc/src/lib.rt:28` |
| X170 | derived | `control.call` | `examples/exprc/src/lib.rt:28` |
| X171 | derived | `control.call` | `examples/exprc/src/lib.rt:29` |
| X172 | derived | `control.end` | `examples/exprc/src/lib.rt:30` |
| X173 | derived | `control.only_ends` | `examples/exprc/src/lib.rt:25` |
| X174 | derived | `control.call` | `examples/exprc/src/lib.rt:36` |
| X175 | derived | `control.call` | `examples/exprc/src/lib.rt:36` |
| X176 | derived | `control.end` | `examples/exprc/src/lib.rt:36` |
| X177 | derived | `control.only_ends` | `examples/exprc/src/lib.rt:33` |
| X178 | derived | `control.call` | `examples/exprc/src/link.rt:27` |
| X179 | derived | `control.call` | `examples/exprc/src/link.rt:28` |
| X180 | derived | `control.call` | `examples/exprc/src/link.rt:29` |
| X181 | derived | `control.call` | `examples/exprc/src/link.rt:29` |
| X182 | derived | `control.call` | `examples/exprc/src/link.rt:30` |
| X183 | derived | `control.call` | `examples/exprc/src/link.rt:30` |
| X184 | derived | `control.call` | `examples/exprc/src/link.rt:31` |
| X185 | derived | `control.end` | `examples/exprc/src/link.rt:31` |
| X186 | derived | `control.only_ends` | `examples/exprc/src/link.rt:24` |
| X187 | derived | `control.call` | `examples/exprc/src/link.rt:42` |
| X188 | derived | `control.call` | `examples/exprc/src/link.rt:43` |
| X189 | derived | `control.call` | `examples/exprc/src/link.rt:43` |
| X190 | derived | `control.call` | `examples/exprc/src/link.rt:44` |
| X191 | derived | `control.call` | `examples/exprc/src/link.rt:44` |
| X192 | derived | `control.end` | `examples/exprc/src/link.rt:45` |
| X193 | derived | `control.only_ends` | `examples/exprc/src/link.rt:36` |
| X194 | derived | `control.call` | `examples/exprc/src/link.rt:57` |
| X195 | derived | `control.end` | `examples/exprc/src/link.rt:57` |
| X196 | derived | `control.only_ends` | `examples/exprc/src/link.rt:48` |
| X197 | derived | `control.call` | `examples/exprc/src/link.rt:67` |
| X198 | derived | `control.call` | `examples/exprc/src/link.rt:68` |
| X199 | derived | `control.call` | `examples/exprc/src/link.rt:68` |
| X200 | derived | `control.call` | `examples/exprc/src/link.rt:68` |
| X201 | derived | `control.call` | `examples/exprc/src/link.rt:69` |
| X202 | derived | `control.call` | `examples/exprc/src/link.rt:69` |
| X203 | derived | `control.call` | `examples/exprc/src/link.rt:69` |
| X204 | derived | `control.call` | `examples/exprc/src/link.rt:70` |
| X205 | derived | `control.call` | `examples/exprc/src/link.rt:70` |
| X206 | derived | `control.call` | `examples/exprc/src/link.rt:70` |
| X207 | derived | `control.end` | `examples/exprc/src/link.rt:71` |
| X208 | derived | `control.only_ends` | `examples/exprc/src/link.rt:60` |
| X209 | derived | `control.call` | `examples/exprc/src/link.rt:85` |
| X210 | derived | `control.end` | `examples/exprc/src/link.rt:85` |
| X211 | derived | `control.only_ends` | `examples/exprc/src/link.rt:74` |
| X212 | derived | `control.call` | `examples/exprc/src/link.rt:101` |
| X213 | derived | `control.call` | `examples/exprc/src/link.rt:101` |
| X214 | derived | `control.end` | `examples/exprc/src/link.rt:101` |
| X215 | derived | `control.only_ends` | `examples/exprc/src/link.rt:95` |
| X216 | derived | `control.call` | `examples/exprc/src/link.rt:116` |
| X217 | derived | `control.call` | `examples/exprc/src/link.rt:124` |
| X218 | derived | `control.call` | `examples/exprc/src/link.rt:124` |
| X219 | derived | `control.call` | `examples/exprc/src/link.rt:124` |
| X220 | derived | `control.call` | `examples/exprc/src/link.rt:125` |
| X221 | derived | `control.call` | `examples/exprc/src/link.rt:125` |
| X222 | derived | `control.end` | `examples/exprc/src/link.rt:130` |
| X223 | derived | `control.only_ends` | `examples/exprc/src/link.rt:105` |
| X224 | derived | `control.call` | `examples/exprc/src/link.rt:137` |
| X225 | derived | `control.end` | `examples/exprc/src/link.rt:137` |
| X226 | derived | `control.only_ends` | `examples/exprc/src/link.rt:133` |
| X227 | derived | `control.call` | `examples/exprc/src/link.rt:160` |
| X228 | derived | `control.call` | `examples/exprc/src/link.rt:160` |
| X229 | derived | `control.call` | `examples/exprc/src/link.rt:161` |
| X230 | derived | `control.end` | `examples/exprc/src/link.rt:162` |
| X231 | derived | `control.only_ends` | `examples/exprc/src/link.rt:142` |
| X232 | derived | `control.call` | `examples/exprc/src/link.rt:191` |
| X233 | derived | `control.call` | `examples/exprc/src/link.rt:192` |
| X234 | derived | `control.call` | `examples/exprc/src/link.rt:193` |
| X235 | derived | `control.end` | `examples/exprc/src/link.rt:194` |
| X236 | derived | `control.only_ends` | `examples/exprc/src/link.rt:166` |
| X237 | derived | `control.call` | `examples/exprc/cli/src/main.rt:22` |
| X238 | derived | `control.call` | `examples/exprc/cli/src/main.rt:25` |
| X239 | derived | `control.call` | `examples/exprc/cli/src/main.rt:26` |
| X240 | derived | `control.call` | `examples/exprc/cli/src/main.rt:27` |
| X241 | derived | `control.call` | `examples/exprc/cli/src/main.rt:33` |
| X242 | derived | `control.call` | `examples/exprc/cli/src/main.rt:33` |
| X243 | derived | `control.end` | `examples/exprc/cli/src/main.rt:23` |
| X244 | derived | `control.end` | `examples/exprc/cli/src/main.rt:31` |
| X245 | derived | `control.end` | `examples/exprc/cli/src/main.rt:34` |
| X246 | derived | `control.end` | `examples/exprc/cli/src/main.rt:35` |
| X247 | derived | `control.only_ends` | `examples/exprc/cli/src/main.rt:20` |
| X248 | derived | `control.call` | `examples/exprc/cli/src/main.rt:41` |
| X249 | derived | `control.call` | `examples/exprc/cli/src/main.rt:44` |
| X250 | derived | `control.call` | `examples/exprc/cli/src/main.rt:48` |
| X251 | derived | `control.loop` | `examples/exprc/cli/src/main.rt:43` |
| X252 | derived | `control.end` | `examples/exprc/cli/src/main.rt:44` |
| X253 | derived | `control.end` | `examples/exprc/cli/src/main.rt:46` |
| X254 | derived | `control.only_ends` | `examples/exprc/cli/src/main.rt:39` |
| X255 | contract | `callee.contract` | `library/std/src/io.rt:90` |
| X256 | derived | `control.call` | `examples/exprc/cli/src/main.rt:55` |
| X257 | derived | `control.call` | `examples/exprc/cli/src/main.rt:56` |
| X258 | derived | `control.loop` | `examples/exprc/cli/src/main.rt:55` |
| X259 | derived | `control.end` | `examples/exprc/cli/src/main.rt:56` |
| X260 | derived | `control.end` | `examples/exprc/cli/src/main.rt:59` |
| X261 | derived | `control.only_ends` | `examples/exprc/cli/src/main.rt:53` |
| X262 | contract | `callee.contract` | `library/std/src/io.rt:109` |
| X263 | derived | `control.call` | `examples/exprc/cli/src/parse.rt:10` |
| X264 | derived | `control.call` | `examples/exprc/cli/src/parse.rt:11` |
| X265 | derived | `control.call` | `examples/exprc/cli/src/parse.rt:14` |
| X266 | derived | `control.call` | `examples/exprc/cli/src/parse.rt:15` |
| X267 | derived | `control.call` | `examples/exprc/cli/src/parse.rt:17` |
| X268 | derived | `control.call` | `examples/exprc/cli/src/parse.rt:17` |
| X269 | derived | `control.call` | `examples/exprc/cli/src/parse.rt:17` |
| X270 | derived | `control.call` | `examples/exprc/cli/src/parse.rt:18` |
| X271 | derived | `control.call` | `examples/exprc/cli/src/parse.rt:19` |
| X272 | derived | `control.call` | `examples/exprc/cli/src/parse.rt:24` |
| X273 | derived | `control.call` | `examples/exprc/cli/src/parse.rt:25` |
| X274 | derived | `control.call` | `examples/exprc/cli/src/parse.rt:29` |
| X275 | derived | `control.loop` | `examples/exprc/cli/src/parse.rt:13` |
| X276 | derived | `control.end` | `examples/exprc/cli/src/parse.rt:30` |
| X277 | derived | `control.only_ends` | `examples/exprc/cli/src/parse.rt:9` |
| X278 | derived | `control.call` | `examples/exprc/cli/src/parse.rt:35` |
| X279 | derived | `control.call` | `examples/exprc/cli/src/parse.rt:36` |
| X280 | derived | `control.call` | `examples/exprc/cli/src/parse.rt:39` |
| X281 | derived | `control.call` | `examples/exprc/cli/src/parse.rt:40` |
| X282 | derived | `control.call` | `examples/exprc/cli/src/parse.rt:41` |
| X283 | derived | `control.call` | `examples/exprc/cli/src/parse.rt:42` |
| X284 | derived | `control.call` | `examples/exprc/cli/src/parse.rt:45` |
| X285 | derived | `control.call` | `examples/exprc/cli/src/parse.rt:46` |
| X286 | derived | `control.call` | `examples/exprc/cli/src/parse.rt:47` |
| X287 | derived | `control.call` | `examples/exprc/cli/src/parse.rt:48` |
| X288 | derived | `control.call` | `examples/exprc/cli/src/parse.rt:49` |
| X289 | derived | `control.end` | `examples/exprc/cli/src/parse.rt:37` |
| X290 | derived | `control.end` | `examples/exprc/cli/src/parse.rt:43` |
| X291 | derived | `control.end` | `examples/exprc/cli/src/parse.rt:51` |
| X292 | derived | `control.end` | `examples/exprc/cli/src/parse.rt:53` |
| X293 | derived | `control.only_ends` | `examples/exprc/cli/src/parse.rt:34` |
| X294 | derived | `control.call` | `examples/exprc/cli/src/parse.rt:57` |
| X295 | derived | `control.call` | `examples/exprc/cli/src/parse.rt:57` |
| X296 | derived | `control.call` | `examples/exprc/cli/src/parse.rt:57` |
| X297 | derived | `control.end` | `examples/exprc/cli/src/parse.rt:57` |
| X298 | derived | `control.only_ends` | `examples/exprc/cli/src/parse.rt:56` |
| X299 | derived | `control.end` | `examples/exprc/cli/src/parse.rt:62` |
| X300 | derived | `control.end` | `examples/exprc/cli/src/parse.rt:63` |
| X301 | derived | `control.end` | `examples/exprc/cli/src/parse.rt:64` |
| X302 | derived | `control.only_ends.no_call` | `examples/exprc/cli/src/parse.rt:60` |
| X303 | derived | `control.end` | `examples/exprc/cli/src/parse.rt:70` |
| X304 | derived | `control.end` | `examples/exprc/cli/src/parse.rt:71` |
| X305 | derived | `control.end` | `examples/exprc/cli/src/parse.rt:72` |
| X306 | derived | `control.end` | `examples/exprc/cli/src/parse.rt:73` |
| X307 | derived | `control.end` | `examples/exprc/cli/src/parse.rt:74` |
| X308 | derived | `control.end` | `examples/exprc/cli/src/parse.rt:75` |
| X309 | derived | `control.end` | `examples/exprc/cli/src/parse.rt:76` |
| X310 | derived | `control.only_ends.no_call` | `examples/exprc/cli/src/parse.rt:68` |
| X311 | derived | `control.call` | `examples/exprc/cli/src/parse.rt:81` |
| X312 | derived | `control.call` | `examples/exprc/cli/src/parse.rt:81` |
| X313 | derived | `control.call` | `examples/exprc/cli/src/parse.rt:81` |
| X314 | derived | `control.call` | `examples/exprc/cli/src/parse.rt:81` |
| X315 | derived | `control.end` | `examples/exprc/cli/src/parse.rt:81` |
| X316 | derived | `control.end` | `examples/exprc/cli/src/parse.rt:81` |
| X317 | derived | `control.only_ends` | `examples/exprc/cli/src/parse.rt:80` |
| X318 | derived | `control.call` | `examples/exprc/cli/src/parse.rt:85` |
| X319 | derived | `control.end` | `examples/exprc/cli/src/parse.rt:85` |
| X320 | derived | `control.only_ends` | `examples/exprc/cli/src/parse.rt:84` |
| V1 | derived | `flow.parameter` | `examples/exprc/src/assembler.rt:102` |
| V2 | derived | `flow.result` | `examples/exprc/src/assembler.rt:105` |
| V3 | derived | `flow.other` | `examples/exprc/src/assembler.rt:106` |
| V4 | derived | `flow.other` | `examples/exprc/src/assembler.rt:106` |
| V5 | derived | `flow.assign` | `examples/exprc/src/assembler.rt:108` |
| V6 | derived | `value.constant` | `examples/exprc/src/assembler.rt:98` |
| V7 | derived | `flow.parameter` | `examples/exprc/src/assembler.rt:113` |
| V8 | derived | `flow.parameter` | `examples/exprc/src/assembler.rt:113` |
| V9 | derived | `flow.other` | `examples/exprc/src/assembler.rt:113` |
| V10 | derived | `flow.other` | `examples/exprc/src/assembler.rt:113` |
| V11 | derived | `flow.other` | `examples/exprc/src/assembler.rt:113` |
| V12 | derived | `flow.other` | `examples/exprc/src/assembler.rt:113` |
| V13 | derived | `flow.other` | `examples/exprc/src/assembler.rt:113` |
| V14 | derived | `flow.other` | `examples/exprc/src/assembler.rt:113` |
| V15 | derived | `flow.other` | `examples/exprc/src/assembler.rt:113` |
| V16 | derived | `flow.other` | `examples/exprc/src/assembler.rt:113` |
| V17 | derived | `flow.other` | `examples/exprc/src/assembler.rt:113` |
| V18 | derived | `flow.other` | `examples/exprc/src/assembler.rt:113` |
| V19 | derived | `flow.other` | `examples/exprc/src/assembler.rt:113` |
| V20 | derived | `flow.other` | `examples/exprc/src/assembler.rt:113` |
| V21 | derived | `flow.other` | `examples/exprc/src/assembler.rt:113` |
| V22 | derived | `flow.other` | `examples/exprc/src/assembler.rt:113` |
| V23 | derived | `flow.other` | `examples/exprc/src/assembler.rt:113` |
| V24 | derived | `flow.other` | `examples/exprc/src/assembler.rt:113` |
| V25 | derived | `flow.other` | `examples/exprc/src/assembler.rt:113` |
| V26 | derived | `flow.parameter` | `examples/exprc/src/assembler.rt:142` |
| V27 | derived | `flow.parameter` | `examples/exprc/src/assembler.rt:142` |
| V28 | derived | `flow.parameter` | `examples/exprc/src/assembler.rt:142` |
| V29 | derived | `flow.parameter` | `examples/exprc/src/assembler.rt:157` |
| V30 | derived | `flow.parameter` | `examples/exprc/src/assembler.rt:157` |
| V31 | derived | `flow.parameter` | `examples/exprc/src/assembler.rt:157` |
| V32 | derived | `flow.parameter` | `examples/exprc/src/assembler.rt:157` |
| V33 | derived | `flow.other` | `examples/exprc/src/assembler.rt:163` |
| V34 | derived | `flow.parameter` | `examples/exprc/src/assembler.rt:173` |
| V35 | derived | `flow.parameter` | `examples/exprc/src/assembler.rt:173` |
| V36 | derived | `flow.parameter` | `examples/exprc/src/assembler.rt:173` |
| V37 | derived | `flow.parameter` | `examples/exprc/src/assembler.rt:187` |
| V38 | derived | `flow.parameter` | `examples/exprc/src/assembler.rt:187` |
| V39 | derived | `flow.parameter` | `examples/exprc/src/assembler.rt:194` |
| V40 | derived | `flow.parameter` | `examples/exprc/src/assembler.rt:200` |
| V41 | derived | `flow.parameter` | `examples/exprc/src/assembler.rt:200` |
| V42 | derived | `flow.parameter` | `examples/exprc/src/assembler.rt:200` |
| V43 | derived | `flow.assign` | `examples/exprc/src/assembler.rt:208` |
| V44 | derived | `flow.assign` | `examples/exprc/src/assembler.rt:209` |
| V45 | derived | `value.constant` | `examples/exprc/src/elf.rt:14` |
| V46 | derived | `value.unresolved` | `examples/exprc/src/elf.rt:20` |
| V47 | derived | `value.constant` | `examples/exprc/src/elf.rt:17` |
| V48 | derived | `value.constant` | `examples/exprc/src/elf.rt:16` |
| V49 | derived | `flow.parameter` | `examples/exprc/src/elf.rt:29` |
| V50 | derived | `flow.other` | `examples/exprc/src/elf.rt:40` |
| V51 | derived | `flow.other` | `examples/exprc/src/elf.rt:42` |
| V52 | derived | `flow.result` | `examples/exprc/src/elf.rt:47` |
| V53 | derived | `value.constant` | `examples/exprc/src/elf.rt:22` |
| V54 | derived | `value.constant` | `examples/exprc/src/elf.rt:23` |
| V55 | derived | `value.constant` | `examples/exprc/src/elf.rt:18` |
| V56 | derived | `value.constant` | `examples/exprc/src/elf.rt:19` |
| V57 | derived | `value.constant` | `examples/exprc/src/elf.rt:24` |
| V58 | derived | `value.unresolved` | `examples/exprc/src/elf.rt:25` |
| V59 | derived | `value.unresolved` | `examples/exprc/src/elf.rt:26` |
| V60 | derived | `flow.parameter` | `examples/exprc/src/elf.rt:52` |
| V61 | derived | `flow.parameter` | `examples/exprc/src/elf.rt:52` |
| V62 | derived | `flow.result` | `examples/exprc/src/elf.rt:60` |
| V63 | derived | `flow.parameter` | `examples/exprc/src/elf.rt:83` |
| V64 | derived | `flow.parameter` | `examples/exprc/src/elf.rt:83` |
| V65 | derived | `flow.parameter` | `examples/exprc/src/elf.rt:83` |
| V66 | derived | `flow.other` | `examples/exprc/src/elf.rt:89` |
| V67 | derived | `flow.other` | `examples/exprc/src/elf.rt:89` |
| V68 | derived | `flow.assign` | `examples/exprc/src/elf.rt:91` |
| V69 | derived | `flow.parameter` | `examples/exprc/src/evaluate.rt:16` |
| V70 | derived | `flow.result` | `examples/exprc/src/evaluate.rt:19` |
| V71 | derived | `flow.result` | `examples/exprc/src/evaluate.rt:20` |
| V72 | derived | `flow.other` | `examples/exprc/src/evaluate.rt:21` |
| V73 | derived | `flow.other` | `examples/exprc/src/evaluate.rt:16` |
| V74 | derived | `flow.other` | `examples/exprc/src/evaluate.rt:16` |
| V75 | derived | `flow.parameter` | `examples/exprc/src/evaluate.rt:37` |
| V76 | derived | `flow.parameter` | `examples/exprc/src/evaluate.rt:37` |
| V77 | derived | `flow.other` | `examples/exprc/src/evaluate.rt:37` |
| V78 | derived | `flow.other` | `examples/exprc/src/evaluate.rt:37` |
| V79 | derived | `flow.other` | `examples/exprc/src/evaluate.rt:37` |
| V80 | derived | `flow.other` | `examples/exprc/src/evaluate.rt:37` |
| V81 | derived | `flow.other` | `examples/exprc/src/evaluate.rt:37` |
| V82 | derived | `flow.other` | `examples/exprc/src/evaluate.rt:37` |
| V83 | derived | `flow.parameter` | `examples/exprc/src/evaluate.rt:61` |
| V84 | derived | `flow.parameter` | `examples/exprc/src/evaluate.rt:74` |
| V85 | derived | `flow.parameter` | `examples/exprc/src/expr.rt:35` |
| V86 | derived | `flow.parameter` | `examples/exprc/src/expr.rt:46` |
| V87 | derived | `flow.parameter` | `examples/exprc/src/expr.rt:46` |
| V88 | derived | `flow.other` | `examples/exprc/src/expr.rt:62` |
| V89 | derived | `flow.other` | `examples/exprc/src/expr.rt:62` |
| V90 | derived | `flow.other` | `examples/exprc/src/expr.rt:62` |
| V91 | derived | `flow.other` | `examples/exprc/src/expr.rt:62` |
| V92 | derived | `flow.other` | `examples/exprc/src/expr.rt:62` |
| V93 | derived | `flow.other` | `examples/exprc/src/expr.rt:62` |
| V94 | derived | `flow.parameter` | `examples/exprc/src/expr.rt:75` |
| V95 | derived | `flow.other` | `examples/exprc/src/expr.rt:76` |
| V96 | derived | `flow.other` | `examples/exprc/src/expr.rt:75` |
| V97 | derived | `flow.other` | `examples/exprc/src/expr.rt:75` |
| V98 | derived | `flow.other` | `examples/exprc/src/expr.rt:75` |
| V99 | derived | `flow.parameter` | `examples/exprc/src/lib.rt:25` |
| V100 | derived | `flow.result` | `examples/exprc/src/lib.rt:28` |
| V101 | derived | `flow.parameter` | `examples/exprc/src/lib.rt:33` |
| V102 | derived | `flow.parameter` | `examples/exprc/src/link.rt:24` |
| V103 | derived | `flow.result` | `examples/exprc/src/link.rt:27` |
| V104 | derived | `flow.result` | `examples/exprc/src/link.rt:42` |
| V105 | derived | `flow.parameter` | `examples/exprc/src/link.rt:48` |
| V106 | derived | `flow.result` | `examples/exprc/src/link.rt:67` |
| V107 | derived | `value.constant` | `examples/exprc/src/link.rt:20` |
| V108 | derived | `value.constant` | `examples/exprc/src/link.rt:22` |
| V109 | derived | `flow.result` | `examples/exprc/src/link.rt:116` |
| V110 | derived | `value.constant` | `examples/exprc/src/link.rt:21` |
| V111 | derived | `flow.parameter` | `examples/exprc/src/link.rt:133` |
| V112 | derived | `flow.parameter` | `examples/exprc/src/link.rt:142` |
| V113 | derived | `flow.parameter` | `examples/exprc/src/link.rt:142` |
| V114 | derived | `flow.result` | `examples/exprc/src/link.rt:160` |
| V115 | derived | `value.constant` | `examples/exprc/src/assembler.rt:100` |
| V116 | derived | `flow.parameter` | `examples/exprc/src/link.rt:166` |
| V117 | derived | `flow.parameter` | `examples/exprc/src/link.rt:166` |
| V118 | derived | `flow.other` | `examples/exprc/src/link.rt:192` |
| V119 | derived | `value.constant` | `examples/exprc/cli/src/main.rt:18` |
| V120 | derived | `value.constant` | `examples/exprc/cli/src/main.rt:14` |
| V121 | derived | `value.constant` | `examples/exprc/cli/src/main.rt:17` |
| V122 | derived | `value.constant` | `examples/exprc/cli/src/main.rt:13` |
| V123 | derived | `value.constant` | `examples/exprc/cli/src/main.rt:16` |
| V124 | derived | `flow.other` | `examples/exprc/cli/src/main.rt:22` |
| V125 | derived | `flow.other` | `examples/exprc/cli/src/main.rt:25` |
| V126 | derived | `value.constant` | `examples/exprc/cli/src/main.rt:12` |
| V127 | derived | `flow.result` | `examples/exprc/cli/src/main.rt:41` |
| V128 | derived | `flow.literal` | `examples/exprc/cli/src/main.rt:42` |
| V129 | derived | `flow.result` | `examples/exprc/cli/src/main.rt:44` |
| V130 | derived | `callee.same_value` | `library/std/src/io.rt:72` |
| V131 | derived | `flow.parameter` | `examples/exprc/cli/src/main.rt:53` |
| V132 | derived | `flow.parameter` | `examples/exprc/cli/src/main.rt:53` |
| V133 | derived | `flow.result` | `examples/exprc/cli/src/main.rt:56` |
| V134 | derived | `flow.assign` | `examples/exprc/cli/src/main.rt:57` |
| V135 | derived | `flow.parameter` | `examples/exprc/cli/src/parse.rt:9` |
| V136 | derived | `flow.result` | `examples/exprc/cli/src/parse.rt:10` |
| V137 | derived | `flow.result` | `examples/exprc/cli/src/parse.rt:11` |
| V138 | derived | `flow.literal` | `examples/exprc/cli/src/parse.rt:12` |
| V139 | derived | `flow.other` | `examples/exprc/cli/src/parse.rt:13` |
| V140 | derived | `flow.other` | `examples/exprc/cli/src/parse.rt:13` |
| V141 | derived | `flow.assign` | `examples/exprc/cli/src/parse.rt:18` |
| V142 | derived | `flow.assign` | `examples/exprc/cli/src/parse.rt:19` |
| V143 | derived | `flow.assign` | `examples/exprc/cli/src/parse.rt:21` |
| V144 | derived | `flow.other` | `examples/exprc/cli/src/parse.rt:24` |
| V145 | derived | `flow.parameter` | `examples/exprc/cli/src/parse.rt:34` |
| V146 | derived | `flow.parameter` | `examples/exprc/cli/src/parse.rt:34` |
| V147 | derived | `flow.other` | `examples/exprc/cli/src/parse.rt:35` |
| V148 | derived | `flow.result` | `examples/exprc/cli/src/parse.rt:39` |
| V149 | derived | `flow.other` | `examples/exprc/cli/src/parse.rt:41` |
| V150 | derived | `flow.result` | `examples/exprc/cli/src/parse.rt:45` |
| V151 | derived | `flow.result` | `examples/exprc/cli/src/parse.rt:46` |
| V152 | derived | `flow.other` | `examples/exprc/cli/src/parse.rt:48` |
| V153 | derived | `flow.parameter` | `examples/exprc/cli/src/parse.rt:56` |
| V154 | derived | `flow.parameter` | `examples/exprc/cli/src/parse.rt:60` |
| V155 | derived | `flow.parameter` | `examples/exprc/cli/src/parse.rt:68` |
| V156 | derived | `flow.parameter` | `examples/exprc/cli/src/parse.rt:80` |
| V157 | derived | `flow.parameter` | `examples/exprc/cli/src/parse.rt:84` |
| G1 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G2 | derived | `rule` | `bazel/rules.bzl` |
| G3 | derived | `rule` | `rad2v/ingest.py` |
| G4 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G5 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G6 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G7 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G8 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G9 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G10 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G11 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G12 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| G13 | derived | `rule` | `docs/HOW-RAD2V-WORKS.md` |
| Q1 | toolchain | `toolchain.quote` | `../README.md:6` |
| Q2 | toolchain | `toolchain.quote` | `../README.md:72` |
| Q3 | toolchain | `toolchain.quote` | `../README.md:74` |
| Q4 | toolchain | `toolchain.quote` | `../rattle/docs/THREAT_MODEL.md:21` |
| Q5 | toolchain | `toolchain.quote` | `../rattle/docs/THREAT_MODEL.md:22` |
| Q6 | toolchain | `toolchain.quote` | `../rattle/docs/THREAT_MODEL.md:15` |
