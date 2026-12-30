"""Optional local topic selection. Only trusted Python renders results."""
import argparse
import http.client
import json
from pathlib import Path

TOPICS = dict(direction="up versus non-up accuracy", calibration="profit probability quality",
              downside="loss tail and quantile reliability", screen="eligibility and abstention",
              returns="forced historical trades and costs")


def route(question, model):
    conn = http.client.HTTPConnection("127.0.0.1", 11434, timeout=45)
    schema = {"type": "object", "properties": {"topic": {"type": "string", "enum": list(TOPICS)}},
              "required": ["topic"], "additionalProperties": False}
    body = dict(model=model, stream=False, format=schema, options={"temperature": 0},
                messages=[dict(role="system", content="Choose one topic from " + json.dumps(TOPICS)),
                          dict(role="user", content=question)])
    try:
        conn.request("POST", "/api/chat", json.dumps(body), {"Content-Type": "application/json"})
        response = conn.getresponse()
        if response.status != 200:
            raise RuntimeError(f"Local model HTTP {response.status}")
        result = json.loads(json.loads(response.read(65536))["message"]["content"])
        if not isinstance(result, dict) or set(result) != {"topic"} or result["topic"] not in TOPICS:
            raise ValueError("Unexpected model response")
        return result["topic"]
    finally:
        conn.close()


def facts(data):
    b = data["brier"]
    rows = data["paper"]
    return dict(
        direction=f"Directional {data['directional']:.2%}, balanced {data['balanced']:.2%} on {data['scored']} matched candidates.",
        calibration=f"Brier score, lower is better. Constant {b['train_rate']:.5f}, raw {b['raw']:.5f}, calibrated {b['calibrated']:.5f}.",
        downside=f"Observed fraction below predicted 10th percentile {data['q10_breach']:.2%}.",
        screen=f"Peak calibrated probability {data['max_calibrated']:.2%}. Screen trades {rows['screen'][0]['trades']}.",
        returns="\n".join(f"{k} | {r['wins']}/{r['trades']} wins | INR {r['net']:.2f} net | INR {s['net']:.2f} at double cost"
                          for k, (r, s) in rows.items() if k != "screen"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", help="Already installed local Ollama model")
    parser.add_argument("--question")
    args = parser.parse_args()
    if bool(args.model) != bool(args.question):
        parser.error("Supply both model and question or neither")
    report = facts(json.loads(Path(__file__).with_name("results.json").read_text()))
    print("May 2025 historical diagnostic only")
    print(report[route(args.question, args.model)] if args.model else "\n".join(report.values()))
