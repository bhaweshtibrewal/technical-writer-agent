import argparse


def parser():
    p = argparse.ArgumentParser(prog="acme")
    p.add_argument("--format", default="csv")
    p.add_argument("--timeout", type=int, default=30, help="seconds to wait")
    p.add_argument("--dry-run", action="store_true")
    return p
