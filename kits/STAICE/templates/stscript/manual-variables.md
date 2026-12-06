# Manual Quick Replies / STscript examples
Copy each code block separately into a manual Quick Reply or the slash command input. Local chat variables only. These are documented command candidates, not runtime-tested scripts. Set no automatic triggers. Reset is explicitly destructive to the one demo variable; use only in a test chat. The counter measures deliberate button presses, not story turns.

Initialize/reset:
```text
/setvar key=staice_demo_count 0 | /echo Initialized
```
Increment (initialize first):
```text
/incvar staice_demo_count | /echo {{getvar::staice_demo_count}}
```
Read:
```text
/getvar staice_demo_count | /echo {{pipe}}
```
Remove test variable:
```text
/flushvar staice_demo_count
```
Verification: create two chats; initialize independently; click once, inspect value; swipe/regenerate without clicking, inspect again; switch chats; reload; reset; verify no other key changed. Do not assert persistence until observed.
