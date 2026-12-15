# Hypothesis engine — experiment log

One card per strategic bet. One variable per card. The baseline is measured BEFORE the action. Verdicts are written by the independent governor, with exact Search Console numbers; the owner decides kill or scale.

Card format:
```
## H-## | <one-line hypothesis>
- variable: <the single thing being tested>
- target: <query / page / cluster>
- metric: <exact metric> | baseline: <measured value, date, source>
- window: <start> -> <end> (14 to 28 days; cluster bets may run a quarter)
- success rule: <metric >= X by end>
- kill rule: <metric < Y by midpoint> OR <still flat at end>
- prediction band: <low / med / high, written before the data arrives>
- verdict: <by the governor, with exact numbers>
- decision: kill | scale | iterate
```

Rules:
- A card opens with its baseline already measured. "We think it worked" is not a verdict.
- A prediction is written down before the data arrives, so the verdict cannot be rationalised afterwards.
- The window closes on its date. A card that runs past its window without a verdict is a breach the weekly governor reports.

## Open cards

(none)

## Closed cards

(none)

## Lesson register

One line per closed card: what the bet taught, and which gate, doctrine line or measurement it changed.
