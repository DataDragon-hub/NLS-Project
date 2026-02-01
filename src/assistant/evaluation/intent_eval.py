from ..services.nlu_service import parse

print(" INTENT EVAL (imports OK)")

cases = [
    ("What will the weather be like today in Marburg?", "weather_query"),
    ("What will the weather be on Friday in Frankfurt?", "weather_query"),
    ("Will it rain there on Saturday?", "weather_query"),
    ("will it snow in Chennai tomorrow?", "weather_query"),
    ("weather in Inferno", "weather_query"),
    ("clouds in Munich Monday?", "weather_query"),
    ("is it fog in London today?", "weather_query"),
    ("Forecast for Marburg today", "weather_query"),
    ("storm in Paris", "weather_query"),

    ("add an appointment titled Team Meeting for tomorrow", "calendar_create"),
    ("where is my next appointment?", "calendar_next"),
    ("change my appointment tomorrow to Room 15", "calendar_update"),
    ("delete the previously created appointment", "calendar_delete"),

    ("add an appointment titled Doctor Visit for today", "calendar_create"),
    ("where is my next appointment?", "calendar_next"),
    ("change my appointment today to Room 12", "calendar_update"),
    ("delete that appointment", "calendar_delete"),

    ("schedule a appointment next week", "calendar_create"),
    ("Change my location tomorrow to Room 15", "calendar_update"),
    ("Create a meeting titled Team Meeting tomorrow", "calendar_create"),
    ("delete the appointment", "calendar_delete"),
    ("Remove that appointment", "calendar_delete"),



    ("weather yesterday in Marburg", "weather_query"),
    ("hello", "unknown"),
    ("bye", "unknown"),
]



labels = sorted({gold for _, gold in cases})

def prf(tp: int, fp: int, fn: int):
    p = tp / (tp + fp) if (tp + fp) else 0.0
    r = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * p * r) / (p + r) if (p + r) else 0.0
    return p, r, f1

y_true = []
y_pred = []

print("\n INTENT TESTS")
print("=" * 60)

for i, (text, gold) in enumerate(cases, 1):
    pred = parse(text).intent
    y_true.append(gold)
    y_pred.append(pred)
    ok = "✓" if pred == gold else "✗"
    print(f"{i:2d}. {text[:45]:45}  gold={gold:15} pred={pred:15} {ok}")

# Accuracy
correct = sum(t == p for t, p in zip(y_true, y_pred))
acc = correct / len(cases)

# Per-class PRF (one-vs-rest)
metrics = {}
for lab in labels:
    tp = sum((t == lab and p == lab) for t, p in zip(y_true, y_pred))
    fp = sum((t != lab and p == lab) for t, p in zip(y_true, y_pred))
    fn = sum((t == lab and p != lab) for t, p in zip(y_true, y_pred))
    p, r, f1 = prf(tp, fp, fn)
    metrics[lab] = (p, r, f1, tp, fp, fn)

macro_f1 = sum(metrics[lab][2] for lab in labels) / len(labels)

print("\n= RESULTS")
print("=" * 60)
print(f"Accuracy: {acc*100:.1f}% ({correct}/{len(cases)})")
print(f"Macro-F1: {macro_f1*100:.1f}%")

print("\nPer-intent:")
for lab in labels:
    p, r, f1, tp, fp, fn = metrics[lab]
    print(f"- {lab:15} P={p:.2f} R={r:.2f} F1={f1:.2f} (TP={tp}, FP={fp}, FN={fn})")
