# Live owned chat panel — bounded native review fixture

Successor to the validated native snapshot fixture. One trusted local disposable project, two independently launched synthetic MCP stdio clients, a single serialized room owner, one native read-only TextEdit panel. The panel starts empty and acknowledges each of four appended revisions before the owner proceeds. First two posts are outstanding concurrently; the subsequent art and logic posts are explicitly ordered. Duplicate requests produce no new snapshot. The room appends and fsyncs before publishing its transcript.

A launcher-owned directory contains at most four immutable full snapshots, each bounded 64 KiB, with exact revision, SHA256 over text and prefix/line progression. The launcher publishes each by local temporary-file rename. The plugin can only read the four fixed names under its synthetic project. It verifies the next revision and digest before updating the same panel; invalid data clears the view and refuses further updates. Owner retains this finite diagnostic history; the prototype does not implement live indefinite retention or rotation, nor authenticate a hostile same-user process (SHA is consistency, not authentication). Default off, no arbitrary path, no network listener, no general editor API, no execution of chat text, no real project or conversation. Prior GitHub coordination board remains cross-swarm authority.

From this directory run:
```
node live-editor-test.cjs <absolute matching trusted editor console executable>
```
Retain parent room.cjs, dispatcher.cjs, and native-view/mcp.cjs. Launcher uses a new temporary directory and isolated profile. It checks four applied revision markers of a single headless native control, exact owner transcript, durable replay, duplicate suppression, both first posts outstanding, ordered followups, bound retention, default-disabled no panel and tampered next digest refusal. Fixture logs kept under temporary folder. Node syntax verified only; actual native execution pending root test. This is a finite trusted local test, not production live chat or remotely accessible MCP. No main or existing game/editor changed.
