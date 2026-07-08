"""
main.py
────────
CLI entry point for ResearchDesk AI.

Usage:
    python main.py "Infosys"
    python main.py "TCS" --save
    python main.py "HDFC Bank" --provider ollama

Run `python main.py --list` to see all bundled companies.
"""
from __future__ import annotations
import argparse
import os
import sys

from graph import run_research
from tools.financial_data import list_available_companies


def main():
    parser = argparse.ArgumentParser(
        description="ResearchDesk AI — multi-agent equity research analyst.")
    parser.add_argument("company", nargs="?",
                        help="Company name or ticker, e.g. 'Infosys' or 'TCS'")
    parser.add_argument("--provider", choices=["groq", "ollama"], default=None,
                        help="LLM provider override (default: env LLM_PROVIDER "
                             "or 'groq')")
    parser.add_argument("--save", action="store_true",
                        help="Save the final report to outputs/<TICKER>_report.md")
    parser.add_argument("--list", action="store_true",
                        help="List bundled companies and exit")
    parser.add_argument("--quiet", action="store_true",
                        help="Suppress the orchestration trace log")
    args = parser.parse_args()

    if args.list:
        print("Bundled companies:", ", ".join(list_available_companies()))
        return

    if not args.company:
        parser.print_help()
        sys.exit(1)

    if args.provider:
        os.environ["LLM_PROVIDER"] = args.provider

    result = run_research(args.company, verbose=not args.quiet)
    print("\n" + result["final_report"])

    if args.save:
        ticker = result["research"]["ticker"]
        out_path = os.path.join("outputs", f"{ticker}_report.md")
        os.makedirs("outputs", exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(result["final_report"])
        print(f"\n✅ Report saved to {out_path}")


if __name__ == "__main__":
    main()
