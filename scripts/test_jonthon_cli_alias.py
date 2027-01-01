import os, subprocess, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
class RenameContract(unittest.TestCase):
    def invoke(self, name, *args, tools_path=False):
        e = os.environ.copy(); e["PYTHONPATH"] = str(ROOT / "tools") if tools_path else str(ROOT)
        target = name if tools_path else "tools." + name
        p = subprocess.run([sys.executable, "-m", target, *args], cwd=ROOT, env=e, capture_output=True, text=True)
        return p.returncode, " ".join((p.stdout+p.stderr).replace("jonthon_data", "mira_data").split())
    def test_new_and_legacy_help(self):
        for p in (False, True):
            for args in (("--help",), ("fetch", "--help"), ("technical", "--help"), ("invalid-command",)):
                with self.subTest(tools_path=p,args=args):
                    self.assertEqual(self.invoke("mira_data", *args, tools_path=p), self.invoke("jonthon_data", *args, tools_path=p))
if __name__ == "__main__": unittest.main()
