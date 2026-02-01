from ..services.nlu_service import parse
from ..app.dialogue_manager import handle
from ..app.dialogue_state import DialogueState

print(" TASK SUCCESS EVAL (imports OK)")

tests = [
    "What will the weather be like today in Marburg?",
    "What will the weather be on Friday in Frankfurt?",
    "Will it rain there on Saturday?",
    "is it sunny in Paris today?",
    "will it snow in Rome tomorrow?",
    "weather in Inferno",
    "clouds in Mumbai Monday?",
    "is it fog in Salem today?",
    "windy in Cache this weekend",
    "storm in Nuke",
    "add an appointment titled Team Meeting for tomorrow",
    "where is my next appointment?",
    "change my appointment tomorrow to Room 15",
    "delete the previously created appointment",
    "Add an appointment titled XYZ for the 12th of January",
    "where is my next appointment?",
    "Change the place for my appointment tomorrow",
    "Delete the previously created appointment",
    "schedule a call next week",
    "delete the recent appointment",
    "how is the weather in Chennai",
    "hello",
]



FAIL_PREFIXES = (
    "Sorry, I didn't understand",
    "Which city should I check the weather for?",
    "Which appointment should I delete?",
    "Which appointment should I change?",
    "What should I change it to?",
    "I need a date to create the appointment.",
)

def task_success(reply: str) -> bool:
    r = (reply or "").strip()
    return r != "" and not any(r.startswith(p) for p in FAIL_PREFIXES)

print("\n TASK SUCCESS TESTS")
print("=" * 60)

state = DialogueState()  
passed = 0

for i, text in enumerate(tests, 1):
    nlu = parse(text)
    reply, state = handle(text, state)

    ok = task_success(reply)
    passed += int(ok)

    print(f"\nTEST {i}: {text}")
    print(f"  intent: {nlu.intent}")
    print(f"  reply:  {reply[:110]}...")
    print(f"  TASK SUCCESS: {'✓' if ok else '✗'}")

print(f"\n TASK SUCCESS RATE: {passed}/{len(tests)} = {passed/len(tests)*100:.0f}%")
