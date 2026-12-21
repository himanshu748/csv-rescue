# CSV Rescue

![tag:innovationlab](https://img.shields.io/badge/innovationlab-3D8BD3)
![tag:hackathon](https://img.shields.io/badge/hackathon-5F43F1)

A Fetch.ai agent for the dull moment between a signup export and the next system.
Ask it to audit an example, see which rows would fail, then get a clean import and
a separate review queue. It does the work in chat: no spreadsheet template, setup
wizard, browser extension, or LLM guessing at bad rows.

## See a result before sharing data

[**Preview a synthetic export and both results →**](examples/sample-preview.md)

No upload, installation or sign-in is needed for the preview. It shows the
original workshop CSV, the import-ready output, and the separate review queue.

- **Hosted demo:** runs a built-in synthetic sample. It cannot accept your files.
- **Own CSV:** run the companion on your machine at `127.0.0.1`. The browser
  sends the selected file only to that local Python process, not to Fetch.ai
  or a remote server. The app does not log or persist it. Downloaded outputs
  are saved by your browser in the usual way.
- **Agentverse / ASI:One:** text you send is shared with the chat provider.
  Use synthetic or non-sensitive examples only.

## Try it in chat

- **Audit sample** checks a built-in, made-up workshop export.
- **Repair sample** returns two copyable CSV blocks. The sample has 8 input rows,
  4 importable rows, 3 retained for human review, and 1 exact duplicate.
- To test custom **synthetic** data, start a message with the exact phrase
  `audit synthetic csv` or `repair synthetic csv`, then put the data in one
  fenced `csv` block on the following lines. Chat accepts up to 4 KB.
- Do not paste real attendee names, email lists, credentials, or other sensitive
  data in ASI:One. For personal files, run the browser companion locally.

CSV Rescue calculates the result with a fixed Python worker; it uses a standard
CSV parser, checks structural and email problems, flags exact duplicates after
normalization, escapes formula-like text, and never invents missing addresses.
Column widths that disagree with the header are placed in the review queue
rather than silently padded. The worker does not fetch URLs or execute pasted
content. In particular, CSV text is never passed to a shell.

## Fetch.ai / Agentverse publishing and evidence

1. Create a hosted agent in Agentverse called **CSV Rescue**. Paste all of
   [hosted_csv_rescue.py](hosted_csv_rescue.py) into its editor and run. No secret
   is required in the code. The generated file contains the worker, sample and
   chat adapter and imports the standard ACP protocol spec.
2. Add this README to the agent metadata. Suggested description:
   "Audits and repairs messy event CSV exports directly in chat. Returns an
   import-ready CSV plus a separate review queue. Try audit sample, then repair sample."
3. Verify the agent in Agentverse Playground. Find it in ASI:One by its actual
   exact name or agent address, and repeat both steps directly there. Record the
   public Agentverse address, actual ASI:One URL, and a real shared demo chat.
4. The contest also requires a public repo and a 3–5 minute ASI:One demo. Neither
   a mocked protocol test nor a browser screenshot substitutes for the in-chat
   round trip.

**Agent address:** `agent1qtph6v5pf2gfe68xt2x6vtetu3y0e6u0rwlreljzcuzl5anm790u7e68xzy`

**Agentverse status:** Hosted and running. A real [Agentverse Playground run](https://agentverse.ai/agents/details/agent1qtph6v5pf2gfe68xt2x6vtetu3y0e6u0rwlreljzcuzl5anm790u7e68xzy/playground/profile) of `repair sample` returned 8 input rows, 4 ready, 3 for review, and 1 duplicate. The owner dashboard link may require sign-in. [Open the live CSV Rescue agent in ASI:One](https://asi1.ai/ai/agent1qtph6v5pf2gfe68xt2x6vtetu3y0e6u0rwlreljzcuzl5anm790u7e68xzy) in a new tab and send `repair sample`. ASI:One may reject the event site’s embedded frame; the direct link avoids that frame.

## Local browser companion

Python 3.10+, standard library only:

```sh
python app.py
# Open http://127.0.0.1:8765.
python -m unittest test_rescue -v
```

Select **Preview sample results** to see the input and both outputs inline,
plus the issue ledger and downloads. A private
loopback server also accepts UTF-8 files up to 128 KB, 2,000 rows and 40 columns.
Public bindings disable file uploads by default (`--public-demo` also does this
on loopback). The browser companion is deliberately separate from the ACP
conversation so the contest workflow can be completed entirely in chat.
Neither local path persists uploaded CSV files.

To regenerate the paste-ready agent after changes, run `python build_agent.py`.

For the ACP test, install `requirements.txt` in an isolated virtualenv and run
`python test_chat.py`. It exercises real SDK models with an in-memory transport;
it does not register an agent or turn a local test into sponsor proof.

## Disclosure

Created for Merry Shipmas. Python standard CSV library, Fetch.ai uAgents and
Agent Chat Protocol, with OpenAI coding assistance. The sample uses fictional
records and reserved example.com addresses. Sponsor test results must come from
an actual deployment and ASI:One execution.

The optional Playwright smoke test covers the mobile sample, both downloads,
the private file picker, and public upload rejection. Set
`CHROMIUM_EXECUTABLE` when using a non-default Chromium executable.
