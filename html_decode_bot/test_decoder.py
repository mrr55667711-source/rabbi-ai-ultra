"""decoder.py এর functional unit test — কোনো external dependency ছাড়াই চলে।"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import decoder  # noqa: E402

PASSED = 0
FAILED = 0


def check(name, got, expected):
    global PASSED, FAILED
    if got == expected:
        PASSED += 1
        print(f"  PASS  {name}  ->  {got!r}")
    else:
        FAILED += 1
        print(f"  FAIL  {name}\n        got      = {got!r}\n        expected = {expected!r}")


def check_true(name, cond):
    global PASSED, FAILED
    if cond:
        PASSED += 1
        print(f"  PASS  {name}")
    else:
        FAILED += 1
        print(f"  FAIL  {name}")


print("=== HTML Entities ===")
check("basic amp/lt/gt", decoder.decode_html_entities("&lt;b&gt;Hi &amp; bye&lt;/b&gt;"), "<b>Hi & bye</b>")
check("decimal entity", decoder.decode_html_entities("&#2319;"), "\u090f")
check("hex entity", decoder.decode_html_entities("&#x094d;"), "\u094d")
check("double encoded", decoder.decode_html_entities("&amp;amp;"), "&")
check("nbsp", decoder.decode_html_entities("a&nbsp;b"), "a\xa0b")

print("\n=== JS Escapes ===")
check("newline", decoder.decode_js_escapes("hello\\nworld"), "hello\nworld")
check("quote", decoder.decode_js_escapes('say \\"hi\\"'), 'say "hi"')
check("unicode", decoder.decode_js_escapes("\\u09A4"), "\u09a4")

print("\n=== Unicode Escapes ===")
check("u escape", decoder.decode_unicode_escapes("\\u0986"), "\u0986")
check("x escape", decoder.decode_unicode_escapes("\\x41"), "A")
check("mixed", decoder.decode_unicode_escapes("\\u0986\\x42"), "\u0986B")

print("\n=== Percent Encoding ===")
check("bengali percent", decoder.decode_percent_encoding("%E0%A6%86%E0%A6%AA%E0%A6%A8%E0%A6%BF"), "\u0986\u09aa\u09a8\u09bf")
check("ascii percent", decoder.decode_percent_encoding("%41%42%43"), "ABC")
check("invalid percent kept", decoder.decode_percent_encoding("%ZZ"), "%ZZ")

print("\n=== Auto Pipeline ===")
out, applied = decoder.decode_auto("&lt;p&gt;%E0%A6%86&lt;/p&gt;")
check("auto decoded", out, "<p>\u0986</p>")
check_true("auto applied >= 2 steps", len(applied) >= 2)

out2, applied2 = decoder.decode("Hello \\u0986&nbsp;&amp;", mode="auto")
check("mixed real-world", out2, "Hello \u0986\xa0&")

print("\n=== Public API / Validation ===")
try:
    decoder.decode("")
    check_true("empty raises", False)
except ValueError:
    check_true("empty raises ValueError", True)

try:
    decoder.decode("abc", mode="nope")
    check_true("bad mode raises", False)
except ValueError:
    check_true("bad mode raises ValueError", True)

decoded, steps = decoder.decode("&amp;", mode="entities")
check("mode entities", decoded, "&")
check("mode entities step", steps, ["entities"])

decoded, steps = decoder.decode("plain text", mode="auto")
check("plain unchanged", decoded, "plain text")
check("plain no steps", steps, [])

print("\n=== Analyze & Helpers ===")
# "&amp;" x2 + "&#2319;" + "&lt;" + "&gt;" + "&lt;" = 7 total, 4 unique
rep = decoder.describe("&amp;&amp; &#2319; &lt;b&gt;x&lt;/b&gt;")
check("total entity occurrences", rep["entity_count"], 7)
check("unique entity types", rep["unique_entity_count"], 4)
check_true("is_likely_encoded", rep["is_likely_encoded"] is True)
entities = decoder.find_entities("&amp; &amp; &lt;")
check("unique entities", entities, ["&amp;", "&lt;"])

plain = decoder.to_plain_text("&lt;html&gt;&lt;body&gt;Hello &amp; Welcome&lt;/body&gt;&lt;/html&gt;")
check("plain text extract", plain, "Hello & Welcome")

print("\n=== Quote Mode ===")
check("quotes", decoder.smart_quotes("&quot;hi&quot; &apos;x&apos;"), '"hi" \'x\'')

print(f"\n{'='*45}\nRESULT:  {PASSED} passed, {FAILED} failed\n{'='*45}")
sys.exit(1 if FAILED else 0)
