"""The standalone vec module: verdict build of both crates, then the program, whose test expects exit 33."""
import os, sys
sys.path.insert(0, os.path.expanduser("~"))
import vm_runs as v  # On the VM this file was ~/vm_runs2.py, the same as tests/vm/vm_runs.py.

HERE = os.path.join(v.HOME, "standalone", "vec")
folder = os.path.join(v.EVIDENCE, "standalone-vec")
with open(os.path.join(HERE, "user.bazelrc"), "w") as file:
    file.write(f"common --override_module=rattle={v.RATTLE}\n")
status = v.bazel_build(["//app:app", "//vec:vec"], HERE, os.path.join(folder, "verdict"),
                       {"kind": "verdict-build", "targets": ["//app:app", "//vec:vec"], "project": "standalone-vec"}, timeout=3600)
v.copy_axioms(HERE, os.path.join(folder, "axioms"))
v.run([os.path.join(HERE, "bazel-bin", "app", "app")], HERE, os.path.join(folder, "run"),
      {"kind": "program-run", "target": "//app:app", "expected_exit": 33, "project": "standalone-vec"}, timeout=60)
print("standalone vec verdict", status)
