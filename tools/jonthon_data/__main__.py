"""New product-name entry point, delegating to the existing implementation."""
if __package__ == "tools.jonthon_data":
    from tools.mira_data.__main__ import main
else:
    from mira_data.__main__ import main
if __name__ == "__main__":
    raise SystemExit(main(prog="jonthon_data"))
