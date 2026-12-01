"""備援執行器:環境沒有 pytest 時使用。  python tests/run_tests.py

只探索 tests/test_*.py 內的 test_* 函式並執行(純 assert 風格,與 pytest 相容)。
有 pytest 時請優先使用:  python -m pytest -v
"""
import importlib
import os
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))


def main():
    passed, failed = 0, []
    t0 = time.time()
    for fname in sorted(os.listdir(HERE)):
        if not (fname.startswith("test_") and fname.endswith(".py")):
            continue
        mod = importlib.import_module(fname[:-3])
        for name in sorted(dir(mod)):
            fn = getattr(mod, name)
            if name.startswith("test_") and callable(fn):
                try:
                    fn()
                    passed += 1
                    print(f"PASS {fname}::{name}")
                except Exception:
                    failed.append(f"{fname}::{name}")
                    print(f"FAIL {fname}::{name}")
                    traceback.print_exc()
    print(f"\n通過 {passed},失敗 {len(failed)},耗時 {time.time() - t0:.1f}s")
    for f in failed:
        print("  FAILED", f)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
