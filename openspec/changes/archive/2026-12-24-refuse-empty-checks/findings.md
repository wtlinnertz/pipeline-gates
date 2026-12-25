# Findings

Found in the code review of this change and not fixed in it.

- Low `src/pipeline_gates/results.py` (`_has_jest_todo`): a suite whose `tests` count has more than 4,300 digits stops the gate with Python's own message, which doesn't name the file. The gate still fails, without a stack trace.
- Low `src/pipeline_gates/rtm.py` (`read_junit`): a result file with an unknown encoding still ends in a stack trace. The findings of the change `onboard` list it already, under REQ-522.
