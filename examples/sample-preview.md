# Preview a CSV Rescue result

This example uses fictional records and example.com addresses. Opening this page
does not upload a file, run the hosted agent, or share data with a chat service.

8 input rows → **4 ready to import**, **3 kept for review**, and **1 exact duplicate removed**.

## 1. Original workshop export

[Download the synthetic source CSV](../static/sample.csv?raw=1)

```csv
 Name ,Email,Ticket,Notes
 Maya Chen ,Maya@EXAMPLE.COM, General ,Arriving early
Ishan Rao,ishan@example.com,VIP,"Two guests, one meal"
Maya Chen,Maya@example.com,General,Arriving early
June Park,,General,Needs a follow-up
Lea Ortiz,lea.example.com,VIP,Check address
Ravi Rao,ravi@example.com,General,=1+1
Sam Lee,sam@example.com,General
Noor Khan,noor@example.com,General,First visit
```

## 2. Ready to import

[Download the ready-to-import CSV](ready-to-import.csv?raw=1)

```csv
Name,Email,Ticket,Notes
Maya Chen,Maya@example.com,General,Arriving early
Ishan Rao,ishan@example.com,VIP,"Two guests, one meal"
Ravi Rao,ravi@example.com,General,'=1+1
Noor Khan,noor@example.com,General,First visit
```

The import excludes an exact duplicate and escapes formula-like text. Original data is not overwritten.

## 3. Needs human review

[Download the needs-review CSV](needs-review.csv?raw=1)

| Source line | Reason | Original name | Original email |
| --- | --- | --- | --- |
| 5 | Missing email | June Park | (blank) |
| 6 | Malformed email | Lea Ortiz | `lea.example.com` |
| 8 | Wrong column count | Sam Lee | `sam@example.com` |

```csv
_line,_reason,_original_row_json
5,Missing email,"[""June Park"", """", ""General"", ""Needs a follow-up""]"
6,Malformed email,"[""Lea Ortiz"", ""lea.example.com"", ""VIP"", ""Check address""]"
8,Wrong column count,"[""Sam Lee"", ""sam@example.com"", ""General""]"
```

The review queue retains the original values for rows with malformed or missing
emails or a mismatched number of fields. Nothing is guessed.

**Want to check an actual file?** [Run locally](../README.md#local-browser-companion).
The public demo does not accept uploads. Use only synthetic example data in the
separate Fetch.ai chat flow. [Open CSV Rescue in ASI:One](https://asi1.ai/ai/agent1qtph6v5pf2gfe68xt2x6vtetu3y0e6u0rwlreljzcuzl5anm790u7e68xzy) in a new tab; the event’s embedded frame may block ASI:One.
