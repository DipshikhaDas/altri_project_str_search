# STR Search: Deal Recommendation Tool

## 1. Requirements

- Docker, Docker Compose
- make

## 2. How to Run

```
cp .env.example .env     # all configuration is in this file
docker compose up        # app on http://localhost:3000, API on http://localhost:8000
# OR
make up
make test                # backend + frontend
```

2.1 Data is seeded into the DB on start. The seed step does not rewrite existing data.

2.2 To use the LLM, put a key in `OPENROUTER_API_KEY` in `.env`. Then use one of these commands:

- `make signals` refreshes the next 2 clients that have no signals (`LIMIT=n` changes the number).
- `make signals CLIENTS=C-05,C-09` refreshes only these clients.
- `make signals-all` refreshes all 15 clients.

Or use the `Generate Signals` button in the UI. This generates signals for the client you are currently viewing.

2.3 To use Supabase, set `SUPABASE_URL`, `SUPABASE_KEY` and `SUPABASE_DB_URL`. Then run `make migrate-supabase` and `make seed-supabase`, and set `DB_BACKEND=supabase`.

2.4 Go to `localhost:3000` in the browser to go to the home page

## 3. Architecture

- Layered architecture: Frontend -> Backend -> DB.
- The repository pattern is used for the database. It supports Postgres (for the app, plus a separate DB for tests) and Supabase.
- OpenRouter is used for the LLM (Part B). Only free models are used; no specific free model is pinned.

## 4. UI

- The home page shows a table of clients with a few data points such as name, main focus, budget, etc.
- Clicking a name takes the user to the Details page.

### Client Summary

Mostly taken from the `Clients` table: main focus, budget, markets, etc. If there are data issues, they are also highlighted here.

### AI Extracted Signals

My approach to the Open Problem (Part B). It shows LLM-extracted signals based on the client's call summary, comments, and notes. Signals can be generated here.

### Client Flags

Deadlines, inventory gaps, conflicts, no markets, party risk, revenue issues, etc. are listed here. These help the STR Search rep learn more about the client.

### Market Suggestions

Three markets, based on the client's preference settings. The markets are sorted by the number of eligible deals available.

### Ranked Deals

Our recommended deals. More information about the recommendations is given below. Reactions and comments can also be posted here (only one reaction/comment per deal per user).

The Already Reviewed section shows deals that the client has already reviewed. These are all eligible deals.

### Excluded Deals

A list of all excluded deals that have failed the hard rules, with a small pill showing the reason and the client's feedback. Some deals have a near-miss indicator, meaning the deal failed a hard rule by a very small margin.

The need for the tool is clear here, as clients were shown deals that do not pass the hard rules.

## 5. Part A: Rules and Ranking

Part A does not use free text. It does not use an LLM. The same data always gives the same result.

- The tool calculates the deal maths using the formulas provided in the assessment doc.
- The tool excludes deals that break one or more of the hard rules described in the doc. It also shows short explanations as "pills" in the UI. See "Excluded Deals" in the UI.
- The tool ranks the eligible deals based on a `score`. The main focus carries the most weight in the `score`. A different formula is used for each main focus.
- For scoring the `main_focus` points, a ratio is used instead of a monetary value or percentage. I used my own judgement here, as the ratio of returns or savings per dollar invested seemed like a fair metric.
- For each eligible deal of a client, the points are normalized against all eligible deals of that client. A deal can get a maximum of 30 points for the `main_focus`, so the range of `main_focus` points is between 0 and 30.
- Additional weights are then added to each deal. For example, a deal may get positive points for being in the client's preferred market, or for having a wow factor that the client likes. There are 12 criteria in total. Some of these deduct points; for example, a deal may lose points if it belongs to a market where the client has reacted "thumbs down".
- Reacting positively or negatively to a deal changes the ranking, as it adds/deducts points across all eligible deals.
- The points breakdown can be seen in the UI.
- Already reacted deals are shown in a separate "Already Reviewed" section.
- The top 5 deals by points are shown first. The other eligible deals are hidden from view, but can be accessed via the "Show more" button.
- When calculating, the latest reaction is applied to all eligible deals of the client. A client can dislike a deal in one market, then like a deal in the same market. Because "thumbs up" is the latest reaction, all eligible deals in that market are scored positively. (Frequency/ratio of likes and dislikes could be a future addition.)
- Ties are broken by deal ID.

## 6. Part B: The Open Problem

- The comments on deals, client notes, and call summaries are analyzed by an LLM. A few defined `signals` are extracted from this data. I selected these signals by going through the data, so new data may require adding new signals. The LLM cannot auto-generate signals.
- The generated output follows a strict JSON schema.
- Signals can be generated via a `make` command or from the UI.
- Free models on OpenRouter are used as the LLM, so the cost of each request is currently 0. However, requests are capped at 50 per day.
- Signals are persisted in the DB and are related to the deal and the client.
- The signals include: the client's preferred markets (from the latest reaction/comment), demand for a waterfront property, a new build, or a party market, the maximum cash (from the call summary), and any deadlines.
- The schema also has an `evidence` field for each signal, which can later help developers assess the performance of these LLMs.
- The signals have weights too. There are 7 signal weights in total.
- These weights are added on top of the earlier weights when the LLM is used.
- As the signals depend on LLM extraction, each reaction can potentially change a signal. For example, the LLM may decide from the latest comment that the client wants a waterfront property. That weight will then be applied to all eligible deals.

### LLM Mistakes

I found the LLMs to be wrong sometimes, which may be due to my using free models. I have not used any premium models. These mistakes are not reproducible and happen randomly.

- C-05: the evidence suggests the client wants a waterfront property, but during one run I saw the waterfront signal set to `false` for this client.
- C-03: an empty comment got a hallucinated signal.

### LLM cost

- The cost was $0 as I used free models. However, on average, each 'Generate Summary' call used ~4500 reasoning tokens, ~550 prompt tokens, and ~550 completion tokens.

## 7. Tests

- Backend: deal math, rules, rankings, and API responses have unit tests.
- Frontend: basic unit tests with RTL.
- Run `make test` to run the tests.

## 8. Data Issues and Market IDs

- The data is messy. The tool cleans it at seed time. It writes each problem that it cannot fix to the `data_issues` table. It does not change the seed files or the record IDs.

- A deal has only a `city`. The tool finds the market whose town list contains that city, and writes the market ID on the deal. Three cities needed help:

| Deal  | City in data   | Fix                                                                       |
| ----- | -------------- | ------------------------------------------------------------------------- |
| D-106 | St. Augustine  | Alias to "Saint Augustine" (M-11)                                         |
| D-112 | Mc Gaheysville | Alias to "McGaheysville" (M-04, Shenandoah Valley)                        |
| D-137 | Lake Harmony   | Not in any town list. It is a real Poconos town, so it is mapped to M-01. |

- In the clients table, market names are in the clients' own words. The tool maps each name to one or more market IDs:

| Client text                       | Market IDs                           |
| --------------------------------- | ------------------------------------ |
| "Smokies"                         | M-02 (Smoky Mountains)               |
| "Shenandoah"                      | M-04 (Shenandoah Valley)             |
| "Upstate NY"                      | M-05, M-06 (Catskills, Finger Lakes) |
| "Clearwater"                      | M-08 (Clearwater Area)               |
| "Florida"                         | all FL markets (M-08 to M-11)        |
| "All", empty list                 | no preference                        |
| "Charlotte", "Texas Hill Country" | no match: written to `data_issues`   |

---

## 9 What I researched

- Formulas for the STR properties on Youtube.
- Supabase tutorials
- Locations of United States.

## 10. Assumptions

- I assumed the debt service to be 12 monthly payments.
- The flexible limit is inclusive. The CoC rule is strict (under 3% fails).
- D-116 and D-126 do not share reactions. Only a note links them.
- The profile fields take precedence over the free text in Part A. Part B only flags the conflict.
- The tax savings are used directly from the given data. They were not calculated.

## 11. Questions for STR Search Before Version 2

1. Is debt service a monthly payment × 12, or one annual payment?
2. When a call gives a different cash cap than the budget (C-01, C-03), which one wins?
3. Is the co-host fee per client or per deal? (C-07: the field says 0%, but the notes mention a co-host.)
4. Are D-116 and D-126 two plans for one house? Can a client choose a plan?
5. Will the market list grow?

## 12. Future Work and Improvements

- Reject signals that have no evidence quote, and quotes that are not in the source text.
- Use one fixed model instead of `openrouter/free`. Several models should be compared before picking one.
- Add more information (markets, deals) to LLM requests to extract more signals.
- Fine-tune the weights; these are currently hand-picked with no justification.
- Run the LLM in the background after feedback.
- Consider multiple feedbacks for a deal.
- Better UX and UI.

## 13 Where AI Helped

The project was developed using Claude Code (personal plan) plus hand edits. Sonnet 5.5 was used. AI helped write the code faster and got the core logic right, but it created many UI/UX issues. It also made several bad decisions. For example, instead of using a factory for tests, it used the seed file directly. It also decided to show everything in the summary table, including the counts of all eligible and excluded deals. So every time the page loaded, it calculated all deals and all flags for every client. This could be a massive performance issue if the client and deal lists were large. I spotted it and removed the unnecessary computation from the home table.
