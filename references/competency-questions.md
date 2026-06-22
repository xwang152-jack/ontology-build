# Competency Questions

> "Sketch out the questions a knowledge base based on the ontology should be able to answer." — Gruninger & Fox (1995)

Competency questions (CQs) are the **contract** for the ontology. They are not exhaustive — list 4–8 representative questions. Every class and property must trace to ≥1 CQ.

## How to write them

**Good CQs are:**
- **Concrete** — they name specific kinds of things, not abstractions ("Which wine pairs with grilled lamb?" not "What are the pairing relations?")
- **Answerable** — they have a determinate answer once the KB is populated
- **Distinguishing** — they expose what *must* be in the schema and what may be excluded
- **Domain-bound** — they reflect the stakeholder's actual tasks

**Bad CQs:**
- "What data do we have?" (too generic, schema-free)
- "Tell me everything about wine." (not a question)
- "What is the meaning of life?" (out of scope)

## Templates

Fill in the angle brackets:

| Pattern | Example |
|---|---|
| What `<properties>` should I consider when choosing a `<X>`? | What flavor, body, sugar should I consider when choosing a wine? |
| Is `<X>` suitable for `<Y>`? | Is Cabernet Sauvignon suitable for seafood? |
| Which `<X>` is best for `<Y>`? | Which wine pairs best with grilled meat? |
| What `<features>` of `<X>` affect `<relation>`? | What wine characteristics affect food pairing? |
| How does `<X>` change over `<dimension>`? | How does a wine's aroma change over time? |
| What is the best `<X>` for `<constraint>`? | What is the best Napa Zinfandel vintage? |
| Who/What `<verb>` `<X>`? | Which winery produces Bordeaux? |
| List all `<X>` with `<property>` = `<value>`. | List all wines with color = red and body = full. |

## Anti-patterns to flag during step 1

- CQ answers itself trivially ("Is wine a wine?")
- CQ is about system behavior, not domain knowledge ("How does the app display wines?")
- CQ requires data the user explicitly said is out of scope
- Fewer than 4 CQs — usually means scope is unclear; ask more
- More than 10 CQs — scope creep; consolidate

## Traceability matrix

After step 6, build a matrix in the final summary to the user:

```
| CQ | Supporting classes | Supporting properties |
|----|--------------------|-----------------------|
| Q1 | Wine, Winery       | hasMaker, hasRegion   |
| Q2 | Wine, Food         | pairsWith             |
```

If any row is empty, you've missed modeling something. If any class/property has no row, you've modeled something unnecessary.
