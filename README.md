# Port Authority of New York and New Jersey: Tunnels and Bridges Analytics

A graduate capstone project for the University of New Haven, BANL 6900, Section 01, Group 04.

The Port Authority runs six vehicle crossings between New Jersey and New York. They gave us thirteen years of traffic records and six questions. This repository holds our answers, the dataset we built to get them, the models we trained, and the dashboard we handed over.

**The short version: the system is full, and traffic is moving west.**

## Group members and contributions

| Member | Contribution |
|---|---|
| Smriti Maharjan | Led the data integration across all sources, found and built the external weather and events data, trained the three AutoML models and rebuilt them in Python, ran the counting analysis for Questions 2 and 3, built the Power BI dashboard, and wrote this report and the presentation. |
| Ranjan Adhikari | Cleaned and profiled the All Recorded Traffic file, collected the H2O model outputs used here, and checked the final figures. |
| Biraj Malepati | Prepared and documented the PABT Bus dataset, and researched how other transport agencies use these algorithms. |
| Sanju Shrestha | Prepared and documented the PABT Passenger dataset, and checked every number in this report against the underlying output. |
| Vishnu | Prepared and documented the Facility Mobility Speeds dataset, reviewed the slides, and helped with the appendix material. |

## What we were asked

The brief came from Armando Guzman, a Program Manager at the Port Authority. He was honest about why they needed help: keeping the crossings in good repair takes priority, so the data piles up faster than anyone can look at it.

Six questions:

1. What are the top five factors that affect how drivers use the bridges and terminals?
2. How many toll violators are there, by year, month and week, and by facility?
3. What are the busiest times of year, and how does traffic change with seasons, vehicle type, holidays and New York City events?
4. Did congestion pricing in 2025 shift traffic between facilities?
5. Forecast usage by year beyond 2025, using AutoML.
6. Rebuild the chosen model in Python with Jupyter and Anaconda.

Three of these need models. Two of them, Questions 2 and 3, are counting problems. Asking how many people did not pay is arithmetic, so we counted instead of forcing a model onto it. Question 4 is a before and after comparison.

One thing to flag up front. The brief asks for Azure AutoML. We used H2O AutoML, because H2O is what our course teaches and what the team knows. We set up an Azure Machine Learning workspace and it is still there if the Port Authority prefers it. The platform does not carry the findings either way, because we rebuilt every model by hand in Python and the results agreed.

## The data

### What the Port Authority gave us

| Source | Grain | Size | Period |
|---|---|---|---|
| All Recorded Traffic | Facility, lane, 15 minutes | 5,383,378 rows, 668 MB | Jan 2013 to May 2025 |
| Facility Mobility Speeds | Facility, month, direction | Monthly averages | Jan 2024 to Apr 2025 |
| All Recorded PABT Bus | Carrier, week | Weekly samples | Multi-year |
| All Recorded PABT Passenger | Carrier, week | Weekly samples | Multi-year |

### The two sources we added ourselves

The brief asks how weather and holidays affect traffic, and then supplies neither. Without them, two of the six questions have no answer at all, so we went and found them.

We pulled daily NOAA weather records for the New York City area covering all thirteen years: highest and lowest temperature, rainfall, snowfall and wind speed. NOAA is the US government's own weather service, which matters for a report going back to a public agency.

For the calendar we used the Python `holidays` package for federal and state holidays, then added major New York City events by hand. Both sources join to the traffic data on date, and neither needed any guesswork about facility, because weather and holidays apply across the whole region.

### What we had to sort out

The traffic file used eight facility labels where the other files used six, so we built a crosswalk and applied it everywhere. We checked row counts on both sides of every join. Any row that failed to match got flagged instead of being quietly dropped or filled in.

Speed data joins at month level, because that is the finest grain it exists at. That limit comes back later.

Bus and passenger ridership would not join at all. Those files carry a carrier name and no facility key, so there is no column to match on. Rather than invent a mapping, we cleaned them into a standalone file and put the gap to the client as a question.

### Why we kept the outliers

This was the judgement call that shaped everything after it.

The lowest traffic days in thirteen years are the COVID shutdown and the big snowstorms. A routine cleaning pass that strips statistical outliers would have deleted exactly those days. If we had done that, we would have lost the 30.6% snow effect and the 2020 violation spike, which turned out to be two of the most useful results in the project. We looked into every outlier cluster, found a real cause behind each one, and kept them.

### The table we ended up with

| | |
|---|---|
| Raw traffic records processed | 5,383,378 |
| Rows in the final daily table | 27,157 |
| Columns | 46 |
| Vehicles represented | 1,454,450,250 |
| Facilities | 6 |
| Period | January 2013 to May 2025 |

The totals reconcile at hourly, daily and monthly level. That is how we know nothing went missing or got counted twice across six joins.

## How the project ran

**Phase 1, data integration.** Each team member took one source file, cleaned it and documented it. Smriti and Ranjan took the traffic file, which was by far the largest. We then merged everything into one daily table and added the two external sources. This phase produced the dataset that everything else sits on.

**Phase 2, modelling.** Three models in H2O AutoML, each rebuilt from scratch in Python. We ran every model twice: once with all variables available, once with the obvious structural ones removed. The second run always scored worse and always told us more.

**Phase 3, the answers.** Questions 2 and 3 got a separate Jupyter notebook of grouped counts, because they do not need prediction. Then the Power BI dashboard, this report, and the presentation.

### A rule we had to discover

Three groups of columns in this data each add up exactly to the total:

- `CASH` + `EZPASS` + `VIOLATION` = `TOTAL`
- `AUTOS` + `SMALL_T` + `LARGE_T` + `BUSES` = `TOTAL`
- `CLASS_1` through `CLASS_11` = `TOTAL`

Leave any of those groups in a model that predicts `TOTAL` and the model learns nothing. It adds them up and reports near perfect accuracy. This is target leakage, and you will not see it unless you look. We caught it in the correlation matrix during exploratory analysis and excluded all three groups from every model. They are still very useful as answers to Question 3. They are just useless as model inputs.

## Question 1: what drives usage

We built a regression model on daily traffic volume. A Distributed Random Forest won both runs.

**The first run** predicted raw daily volume from fifteen features and scored R² 0.9916. That looks excellent until you read what it leaned on: facility at 63.89% and lanes open at 31.66%. Those two explain 95.6% between them. The model is accurate and the finding is obvious. Big bridges carry more traffic than small ones, and more open lanes carry more vehicles. A planner cannot do anything with that.

**The second run** predicted traffic per lane instead, with facility and lane count removed. Taking the size of the crossing out of the picture leaves whatever else is going on.

![Variable importance from the second model run](charts/09_factor_importance.png)

Year sits on top at 69%, and we want to be straight about what that is. Nobody crosses the George Washington Bridge because the year happens to be 2019. Year is soaking up the long-run trend plus the COVID collapse, and in particular a change after 2023: average lanes per facility dropped from about 11 to about 5 while total volume stayed flat, so volume per lane roughly doubled. That is an infrastructure change, not driver behaviour.

Set year aside and the top five factors are lowest temperature, wind speed, highest temperature, month of year, and day of week. Three of the top four are weather. Season comes fourth.

At the bottom sit holidays at 0.40% and New York events at 0.12%.

That is the central finding of the whole project. **Demand through these crossings barely flexes.** Commuters and freight cross whatever the weather and whatever the date, because for most of them there is no other route. The agency cannot move traffic with weather advisories or holiday messaging. It can move traffic with tolls and lanes. Worth noting: the congestion pricing flag scores 1.21%, which is higher than snow, holidays and events put together, and that points straight at Question 4.

The second run scores R² 0.0796, and we report that openly. Some of that collapse is a real finding, because traffic per lane genuinely is hard to predict from conditions, and that is what inelastic demand looks like in a model. Some of it is a limit we created ourselves: taking facility out also removed the model's only way to explain real differences between crossings. Both things are true.

## Question 2: toll violators

**81,105,494 unpaid crossings out of 1,454,450,250. An overall rate of 5.58% over thirteen years.**

### By year

![Violation rate by year](charts/01_violation_rate_by_year.png)

The shape tells the story better than the average does. The rate climbs as cash booths close, because a driver with no tag and nobody to hand money to becomes a violation by default. It peaks in 2020, when traffic fell by a fifth and violations went up anyway. Then it drops from 7.9% to 3.44% in a single year between 2022 and 2023, which is the sharpest improvement anywhere in this data.

We do not know what the Port Authority changed in 2023, and we would like to. It is the one thing in this analysis we most want explained.

### By facility

![Violations by facility](charts/02_violations_by_facility.png)

| Facility | Violations | Rate | Share of all violations |
|---|---|---|---|
| George Washington Bridge | 42.1 M | 6.81% | 51.9% |
| Lincoln Tunnel | 13.1 M | 5.72% | 16.2% |
| Holland Tunnel | 8.9 M | 4.80% | 11.0% |
| Goethals Bridge | 8.2 M | 4.06% | 10.1% |
| Outerbridge Crossing | 6.9 M | 3.82% | 8.5% |
| Bayonne Bridge | 1.9 M | 4.87% | 2.3% |

The George Washington Bridge carries 42% of the traffic and 52% of the violations. It is the biggest single problem in the system by a clear margin.

Bayonne is worth a pause, because it is a trap. It has the fewest violations of any crossing and the third worst rate. It is simply a small bridge with low volume and high non-payment. Count and rate point at different places, so any enforcement decision has to say which one it is acting on.

Monthly and weekly breakdowns sit in the Power BI dashboard, where they can be filtered by facility.

### By hour, which is the useful part

![Violation rate by hour of day](charts/03_violation_rate_by_hour.png)

An overnight driver is roughly 60% more likely to go unpaid than a morning commuter.

This leads straight to an operational conclusion. The quietest hours have the worst compliance, but enforcement naturally follows traffic volume, because that is where all the activity is. The effect is that enforcement sits almost exactly where the problem is smallest.

### A model that ranks days by risk

We also trained a classifier to flag high violation days in advance. The target is the top 25% of each facility's own violation-rate days.

The first run reached AUC 0.9949, but year alone carried 51.81% of it, and a model cannot predict into a year it has never seen. The second run dropped year and reached AUC 0.9356, with lane configuration carrying 50.16%.

The operational output is what matters:

| Inspect the worst | Catches | Compared with random |
|---|---|---|
| 10% of days | 39% of high-violation days | 3.9 times better |
| 20% of days | 64% | 3.2 times |
| 30% of days | 78% | 2.6 times |
| 50% of days | 93% | 1.9 times |

Checking the worst 30% of days reaches 78% of all high violation days. That is about 2.6 times the return of checking at random, with no extra staff.

The model agrees with the counting: violations track the tolling equipment, not the driving conditions. Lane configuration outweighs every weather and calendar variable combined, and holiday and event flags score under 0.2% in both runs.

### One question back to the client

The data dictionary says a violation is a vehicle that got through without paying. It does not say whether a toll recovered later by mail still counts. If recovered tolls are excluded, the 2020 peak is a collection problem. If they are included, it is something else. This changes how the headline number reads, and it should be settled before anyone acts on it.

## Question 3: busiest times, and what moves traffic

### By hour, and this one surprised us

![Average traffic by hour of day](charts/04_traffic_by_hour.png)

We expected the usual commuter shape: a morning rush, a quiet middle, an evening rush. That is not what happens. Traffic quadruples between 4am and 6am, from roughly 800 vehicles an hour to 3,000, and then holds there for twelve straight hours. The evening peak beats the morning peak by 5%.

It is a plateau.

That carries a direct cost. **The only window for lane closures and maintenance is 11pm to 4am.** Four hours, not a working day, and there is no second option anywhere in this data.

One caveat we state openly. That flat line is two patterns averaged together. Weekdays do dip at midday and spike at 6am and 5pm. Weekends have no morning rush and peak in the early afternoon. Blended, they make the plateau. So the no-lull finding describes the system as a whole, though the four-hour maintenance window holds whichever day you pick.

### By month and by day of week

![Traffic by month and by day of week](charts/10_month_weekday.png)

August runs 18.7% above January, which is the largest calendar effect in the data. The whole weekly spread, from Friday at 55,089 down to Tuesday at 52,096, is 5.7%.

Put as a hierarchy: hour of day matters a lot, season matters some, day of week barely matters.

### By vehicle type

From the outside these look like six versions of the same asset. They are not.

![Large truck and bus share by crossing](charts/08_vehicle_mix.png)

The George Washington Bridge's 4.68% sounds small until you convert it: that is 29 million large trucks, and 63% of all heavy freight in the system. The Lincoln's bus share is more than ten times any other crossing, because it feeds the Port Authority Bus Terminal directly. The Holland's 0.03% confirms that its large truck ban actually holds.

The planning point is concrete. A freight downturn lands on the George Washington and Goethals, which carry 82% of large trucks between them. A bus disruption lands almost entirely on the Lincoln. One revenue model and one capacity plan across all six would average away the thing that makes them different.

A note on precision: 63% refers to large trucks. If you count small and large trucks together, the George Washington's share is 51% and Goethals is 18%. Still the freight corridor, just less dominant than the headline suggests.

### By weather

![Traffic by snow band](charts/05_snow_effect.png)

An inch of snow removes 16,500 vehicles per crossing per day. That is bigger than any holiday, bigger than any day of the week, and bigger than the entire swing between August and January.

Rain matters less: light rain costs 2.5%, moderate rain 5.1%, heavy rain 8.6%.

Snow is also the only one of these that cannot go on a calendar. Thanksgiving is known a year ahead. Snow is known three days ahead at best. That difference is the strongest argument in this report for staffing against the weather forecast rather than a fixed roster.

### By holidays and events

| Facility | Holiday | NYC event |
|---|---|---|
| Lincoln Tunnel | −11.9% | −9.8% |
| Bayonne Bridge | −11.1% | −1.1% |
| Holland Tunnel | −6.0% | −3.4% |
| Goethals Bridge | −2.7% | +0.6% |
| Outerbridge Crossing | −1.6% | +0.9% |
| George Washington Bridge | −1.8% | **+2.3%** |

Holidays hit the commuter crossings hardest and barely touch the George Washington, because freight and long distance traffic do not take the day off.

The event numbers are more interesting, because the signs go opposite ways. On major New York event days the Lincoln drops 9.8% while the George Washington rises 2.3%. People are not staying home. They are going around. That is measurable diversion, and diversion is exactly what the next question asks about.

## Question 4: congestion pricing

New York switched on Manhattan congestion pricing on 5 January 2025. Only two of the six crossings empty straight into the charging zone: the Lincoln and the Holland. The other four do not. The geography gives us a comparison group for free.

We compared January to April 2025 against January to April 2024. Matched months on both sides, so no part year is being set against a full one. Then we measured two things that come from completely separate systems.

### Volume, from toll transactions

![Change in traffic by facility after congestion pricing](charts/06_congestion_pricing.png)

Both crossings inside the zone fell. Three of the four outside grew. The traffic did not disappear. It moved west.

### Speed, from roadway sensors

| Facility | Speed change | 2024 to 2025 |
|---|---|---|
| Holland Tunnel | +8.6% | 25.7 to 27.9 mph |
| George Washington Bridge | +7.2% | 27.6 to 29.6 mph |
| Lincoln Tunnel | +7.2% | 22.2 to 23.8 mph |
| Goethals Bridge | +2.7% | |
| Bayonne Bridge | +0.8% | |
| Outerbridge Crossing | −0.4% | |

The three congested crossings got meaningfully faster. The Staten Island bridges barely moved, because they were already running at or above free flow speed and had no congestion to relieve.

### Why the two together matter

These are independent measurements. Volume comes from toll transaction counts. Speed comes from roadway sensors. Different equipment, different collection path, no shared way to fail. They agree: fewer vehicles, moving faster, on exactly the crossings the policy targeted and not on the ones it did not.

The finding also survives a change of window. Extending to January through May gives Lincoln −6.0% and Holland −4.5%. Smaller moves, same direction, same conclusion.

### What we will not claim

Four months is four months. We have not controlled for everything else happening in that window, and 2025 had plenty else going on. This is consistent with the policy working. It is not proof that the policy caused it, and we will not present it as more.

Two smaller notes. The Lincoln's free flow speed is 36.4 mph and it now runs at 23.8, so congestion eased without clearing. And because the speed data is monthly rather than daily, we genuinely cannot say how snow or a holiday affects speed. The brief implies that question and the data cannot support it.

## Question 5: forecast beyond 2025

### The problem we had to solve first

H2O AutoML has no time series mode. Feed it a date column and ask for a forecast and you get a model that cannot extrapolate, because tree learners predict by splitting on values they have already seen. Ask a pure tree model about 2028 and it hands back whatever it learned about the last year in its training data.

We reframed the forecast as a regression over time with per facility trend terms. Six `TREND_*` columns carry a time index for each crossing, month is treated as a category to pick up seasonality, and days in month, COVID period and congestion pricing go in as controls.

### What happened

![Thirteen years of history and the forecast to 2028](charts/07_forecast.png)

The winner was a Stacked Ensemble with a GLM metalearner over five base models, RMSE 83,490. The GLM metalearner is the reason the ensemble could extrapolate where a pure tree model could not.

AutoML's own standalone GLM failed completely. It finished last of 603 models with RMSE 1,218,814 and predicted a constant 1,626,902 for every one of the 258 future rows, which is exactly the grand mean. Its own lambda search had over-regularised it. We rebuilt the GLM directly with `lambda_search` off and `lambda = 0`, and its predictions then ranged from 139,827 to 4,313,700 and behaved sensibly.

We include this because it is the kind of failure AutoML will not tell you about. The model sat on the leaderboard with a score, looking like a model, while having collapsed to a single number. Nothing in the interface says so.

### Results

Annual totals, millions of vehicles:

| Facility | 2026 | 2027 | 2028 | Growth |
|---|---|---|---|---|
| George Washington Bridge | 50.98 | 50.93 | 51.12 | +0.3% |
| Lincoln Tunnel | 18.81 | 18.98 | 19.25 | +2.4% |
| Goethals Bridge | 18.62 | 18.79 | 19.07 | +2.4% |
| Holland Tunnel | 15.50 | 15.67 | 15.91 | +2.6% |
| Outerbridge Crossing | 15.31 | 15.49 | 15.75 | +2.9% |
| Bayonne Bridge | 4.23 | 4.44 | 4.69 | +10.9% |
| **System** | **123.5** | **124.3** | **125.8** | **+1.9%** |

An independent GLM cross-check gives 123.3, 124.0 and 125.3, so +1.6% against the ensemble's +1.9%. A gap of three tenths of a percentage point between two different methods is the best evidence we have that the forecast is not an artefact of one model.

For context, 2024 actual was 122.4 million. A 2026 forecast of 123.5 million is +0.9% over two years, which is conservative and plausible.

### What it means

The system is full. Under 2% growth across three whole years is a capacity story. The George Washington Bridge carries 42% of all traffic and grows three tenths of one percent, so it has no headroom left.

The only real growth is Bayonne at 10.9%, and Bayonne is the smallest crossing in the system, sitting outside the charging zone. Next fastest are Outerbridge and Goethals, also outside the zone.

So the forecast arrives where the congestion pricing work arrived, from a different direction and on different data. Demand is moving to the edges because the middle is full. Two independent analyses pointing at the same three Staten Island crossings is the strongest signal in this report about where capital planning attention belongs.

## Question 6: rebuilding the models in Python

All three models were rebuilt from scratch in Jupyter on Anaconda, using pandas and scikit-learn. This was not a translation exercise. The point was to confirm the findings come from the data and not from H2O.

| H2O model | Python version |
|---|---|
| Distributed Random Forest (Models 1a, 1b) | `RandomForestRegressor`, with `max_features=1/3` and `max_samples=0.632` set to match H2O's defaults |
| Stacked Ensemble (Model 2) | `StackingRegressor` with `LinearRegression` as metalearner |
| GBM and Stacked Ensemble (Model 3) | `GradientBoostingClassifier` |

We matched the settings on purpose rather than leaving library defaults alone, because scikit-learn and H2O default differently on exactly the parameters that matter. Using `get_dummies(drop_first=True)` reproduces H2O's reference level behaviour, which gives Bayonne and January as baselines in both tools.

The variable importance rankings matched every time. Exact values differ a little, because the random seeds differ, the tie-breaking in split selection differs, and H2O handles categories differently from one-hot encoding. No variable moved rank in a way that would change a conclusion.

One difference we document rather than hide: scikit-learn's `StackingRegressor` can forecast flatter than H2O's ensemble, because it leans harder on its tree base estimators than H2O's GLM metalearner does. The notebook explains this where it happens.

### Something the rebuild found on its own

The Python work is what surfaced the lane consolidation after 2023. Average lanes per facility per day fell from 11.3 to 5.2 across the period while total volume stayed roughly flat, so volume per lane roughly doubled. That is why year dominates the second run of Model 1. We would not have found the mechanism from the H2O output alone.

## The dashboard

The Power BI file is the main operational deliverable, the thing the Port Authority can keep using after this report is filed.

Seven pages, one per question: Overview, then Goals 1 through 5 with Goal 3 split into when and what affects it.

The data is embedded in the file, loaded in Import mode with no links to outside Excel or text files, as the brief requires. You can email it and it still works.

It cross-filters properly. Data is grouped inside Power BI rather than loaded pre-aggregated, so clicking one crossing redraws every visual on the page for that crossing. Slicers are synced across pages.

A few decisions we made on purpose. Chart titles state the finding rather than describing the axes, so "Overnight drivers are far less likely to pay" instead of "Violation rate by hour". Six fixed facility colours are used on every page, so a crossing is the same colour everywhere. Each chart uses two colours where a comparison is being made and grey for everything else, rather than a different colour per bar. Every page has a short recommendation box. And rates are computed as `DIVIDE(SUM(VIOLATION), SUM(TOTAL))` rather than by averaging a rate column, because averaging would weight a quiet Bayonne day the same as a busy George Washington day.

## What we recommend

Four things. Each one comes out of a finding above.

**Move toll enforcement to the night shift, starting at the George Washington Bridge.** Compliance is worst between 11pm and 4am and best during the morning commute. Enforcement currently follows traffic volume, which puts it where compliance is already strongest. The George Washington is 52% of all violations, so that is where a reallocation returns most. The risk model helps with the targeting: checking the worst 30% of days reaches 78% of high violation days.

**Staff against the weather forecast rather than the calendar.** Snow of an inch or more removes 30.6% of a day's traffic, which is larger than any holiday, any weekday, or the whole seasonal swing. It is also the only big disruption that cannot be scheduled. Holiday rosters get planned a year out. Weather staffing currently is not planned at all.

**Stop treating the six crossings as one network.** The George Washington is the freight corridor, the Lincoln is the bus corridor, the Holland carries neither. A freight downturn, a bus strike and a tourism surge each land somewhere different. One revenue model and one capacity plan across all six averages away the thing that distinguishes them.

**Point capital planning at the Staten Island crossings.** Congestion pricing is pushing traffic west, and the forecast independently puts what little growth exists in the same place: Bayonne at 10.9%, then Outerbridge and Goethals. Two separate analyses on different data pointing at the same three bridges. Meanwhile the George Washington grows 0.3% with no headroom.

Underneath all four sits one constraint: the maintenance window across this system is 11pm to 4am, so any capital programme has to be planned around four-hour nights.

## What we are not claiming

This section matters as much as the findings, so we have put it in plain sight rather than in a footnote.

**2025 is five months, not a year.** The record stops on 31 May 2025, and January through May are the five quietest months. Any chart that totals 2025 as an annual figure makes traffic look as though it collapsed. It did not. Every comparison here uses matched months on both sides.

**Congestion pricing has four months of evidence.** Volume and speed both moved the way the policy intended, on exactly the crossings it targeted. That is consistent with it working. With one spring of data it is not proof, and a full year is needed before anyone treats it as settled.

**Speed data is monthly and starts in 2024.** Good enough to compare facilities and policy periods. Not good enough to answer how snow affects speed, which the brief implies and we cannot do.

**Bus and passenger ridership never joined.** Those files carry no facility key. We prepared and documented them, so Question 1's reference to bridges and terminals is answered for bridges and tunnels only. Going further needs a carrier to facility mapping from the Port Authority.

**The violation definition is ambiguous.** The dictionary does not say whether tolls recovered by mail count. This changes how the 2020 peak reads.

**Model 1's second run has a built-in limit.** Removing facility to expose behavioural drivers also removed the ability to explain real differences between crossings. Part of the drop to R² 0.0796 is a genuine finding about inelastic demand, and part is this limit.

**Wind speed ranking fourth in Model 3 has no plausible mechanism,** so we flag it as probably spurious rather than reporting it as a driver.

**The platform differs from the brief.** Azure AutoML was specified and H2O AutoML was used. The Python rebuilds exist so that choice does not have to be taken on trust.

### What we would want next

Daily speed data, a full year of post-pricing traffic, a carrier to facility mapping for the ridership files, and an answer on the violation definition. Those four would turn the strongest findings here from consistent patterns into defensible ones.

## Tools

| Stage | Tool |
|---|---|
| Data preparation and integration | Python 3, pandas, NumPy |
| External data | NOAA historical weather records, Python `holidays` package |
| Environment | Anaconda, Jupyter Notebook, Visual Studio Code |
| AutoML | H2O AutoML through H2O Flow, run locally |
| Model rebuilds | scikit-learn: `RandomForestRegressor`, `StackingRegressor`, `GradientBoostingClassifier`, `LinearRegression` |
| Visualisation | Microsoft Power BI Desktop, matplotlib |
| Cloud, provisioned but unused | Azure Machine Learning workspace |
| Documents | Microsoft Word, Microsoft PowerPoint |

## What is in this repository

```
├── README.md                              this report
├── charts/                                the ten figures above
├── dashboard/
│   └── PortAuthority_Analytics.pbix       7 pages, data embedded (uploaded separately)
├── docs/
│   ├── Final_Project_Report.docx / .pdf   this report as a document
│   ├── Final_Presentation.pptx            14 slides
│   ├── Progress_Report_1.pdf              phase 1, data integration
│   ├── Progress_Report_2.pdf              phase 2, modelling
│   ├── Capstone_Data_Dictionary.docx      the client's field definitions
│   └── Project_Resources.docx             tools and technologies
├── notebooks/
│   ├── Model1_Python_Rebuild.ipynb        Q1, random forest
│   ├── Model2_Python_Rebuild.ipynb        Q5, forecast
│   ├── Model3_Python_Rebuild.ipynb        Q2, violation risk
│   └── Goal2_Goal3_Analysis.ipynb         Q2 and Q3, counting analysis
├── scripts/
│   ├── build_full_traffic_tables.py       the integration pipeline
│   ├── build_final_report_tables.py       the aggregation tables
│   ├── model2_forecast_files.py           forecast input builder
│   └── ppr1_data_prep/                    phase 1 cleaning scripts, one per source
└── data/
    ├── traffic_daily_facility.csv         27,157 x 46, the final dataset
    ├── traffic_monthly_facility.csv       894 rows, forecast input
    ├── weather_nyc_daily.csv              4,534 rows, NOAA
    ├── holidays_events.csv                holiday and NYC event calendar
    ├── speed_clean.csv                    monthly facility speeds
    └── ridership_clean.csv                PABT bus and passenger, unjoined
```

Two files are not in this repository because of GitHub's size limits: the Port Authority's raw source file `All Recorded Traffic.txt` (668 MB) and the hourly rollup `traffic_hourly_facility.csv` (88 MB). The pipeline in `scripts/` rebuilds both from the raw source.

### Datasets produced

| File | Rows | What it is |
|---|---|---|
| `traffic_daily_facility.csv` | 27,157 × 46 | The final integrated dataset. One row per facility per day, with weather, holidays, events and monthly speed joined |
| `traffic_monthly_facility.csv` | 894 | Monthly rollup, input to the forecast |
| `traffic_hourly_facility.csv` | 643,802 | Hourly rollup, supports the Question 3 hourly work |
| `ridership_clean.csv` | | PABT bus and passenger records, cleaned, unjoined |
| `weather_nyc_daily.csv` | 4,534 | NOAA daily observations, 2013 to 2025 |

### Models

| Model | Question | Winner | Metric |
|---|---|---|---|
| 1a | Q1 | Distributed Random Forest | R² 0.9916 |
| 1b | Q1 | Distributed Random Forest | R² 0.0796 |
| 2 | Q5 | Stacked Ensemble, Best of Family | RMSE 83,490 |
| 3a | Q2 | Stacked Ensemble, All Models | AUC 0.9949 |
| 3b | Q2 | Stacked Ensemble, All Models | AUC 0.9356 |

### Reproducing the work

`build_full_traffic_tables.py` runs the whole pipeline from the raw source files with one command. It reads the raw traffic file, applies the facility crosswalk, cleans and aggregates, joins weather, holidays, events and speed, builds the derived columns, and writes all three output tables. Row counts are asserted at every join. Running it again on the original sources reproduces every figure above.
