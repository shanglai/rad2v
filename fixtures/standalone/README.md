# Standalone fixtures

Rattle programs in their own Bazel modules, outside Rattle's repository, as a user would have
them. rad2v checks itself against them. See `NOTICE` for where they come from.

To build one, clone Rattle, bootstrap its compiler (Linux only), and tell Bazel where it is:

```sh
cd fixtures/standalone/cat
echo "common --override_module=rattle=$HOME/src/rattle-repo/rattle" > user.bazelrc
bazel build //:cat
echo hello | bazel-bin/cat
```

rad2v reads the same setting: `python -m rad2v.extract fixtures/standalone/cat` finds Rattle's
folder through `user.bazelrc`, or take `--rattle PATH`.
