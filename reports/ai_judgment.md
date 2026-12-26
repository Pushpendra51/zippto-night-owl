# M7 — AI Judgment

## Where AI helped

AI assisted during the development of Zippto Night Owl by helping understand the business requirements, structure the analysis workflow, debug Python and SQL code, improve data-cleaning logic, and develop the Streamlit dashboard.

## How I verified AI-generated outputs

I did not blindly trust AI-generated results. I checked:
- Raw and cleaned row counts.
- Duplicate order IDs and refund records.
- UTC-to-IST timestamp conversion.
- SQL aggregations against Python calculations.
- Contribution margin calculations against the supplied cost sheet.
- Experiment results using statistical tests and confidence intervals.
- Dashboard figures against the underlying analysis outputs.

## One limitation or mistake

AI-generated code and suggestions required independent verification. In particular, the project required careful treatment of fixed night-store costs, including store-nights with zero orders. I checked the calculation against the store-night cost sheet rather than relying only on an initial AI-generated formula.

## Final reflection

AI accelerated development and helped with debugging, but the analytical decisions, validation of results, interpretation of business findings, and final recommendations required independent checking and understanding.