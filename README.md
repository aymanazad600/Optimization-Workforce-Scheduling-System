# Workforce scheduling

**Two people are on duty. Both are at the front desk. Who’s answering the phone?**

I built two scheduling tools in Python. One plans who does each job as people come and go. The other builds a two-week work schedule that gives employees enough hours while keeping every location staffed.

[1 · Covering a shift change](#the-15-minute-roster) &nbsp; · &nbsp; [2 · Dividing hours across a team](#the-four-site-schedule) &nbsp; · &nbsp; [Results](#results)

## The 15-minute roster

### Who takes over when Jo goes home?

Imagine a service centre with a front desk and a phone line. At 3:30 pm, Alex greets visitors and Jo answers calls. Jo leaves in 15 minutes, just as Kim arrives. The supervisor needs one person on each job throughout the change.

![On Mon 1 Jan, Jo leaves at 3:45 pm. Alex switches from the front desk to the phones and Kim takes the desk.](docs/screenshots/handoff.png)

*This example uses the times and assignments from a public scheduling challenge. I gave the unnamed workers and tasks familiar names to make the handoff easier to follow.*

### Why a start and finish time isn’t enough

Writing **“Alex works 9 am to 7 pm”** tells the supervisor when Alex is available. It leaves out four changes of duty. Here’s what Alex actually does during that shift in the example.

![On Mon 1 Jan, Alex answers phones at 9 am, covers the desk at 11:45 am, returns to phones at 12:45 pm, takes the desk at 1:45 pm and answers phones from 3:45 to 7 pm.](docs/screenshots/day-eight.png)

I built a schedule for **10 people over seven days**. The number of people needed on each job could change every 15 minutes. Each person had to stay on a task for at least an hour and get at least 14 hours off between shifts.

**Did it work?** I wrote a second program to check both jobs every 15 minutes for the whole week. Across 35 shifts and 302 hours of work, **all 1,344 checks matched demand**. No job had too few or too many people.

<details>
<summary><strong>See the original schedule in RosterViewer</strong></summary>

Each row is one employee. Green represents the front desk in the example and grey represents the phones. Follow row 8 to see Alex change duties.

![RosterViewer showing employees’ activities on the first day.](benchmark_case_study/docs/screenshots/optimal_roster_activities.png)

[Original scheduling challenge and verification](benchmark_case_study/)

</details>

## The four-site schedule

### Every shift is filled. Why is Hayden short of hours?

Imagine you manage a store. You’ve scheduled the right number of people for every shift, but Hayden checks the calendar and sees only **32 hours**. The part-time target is **at least 38 hours** over two weeks.

All shifts last eight hours. Four shifts leave Hayden six hours short. A fifth shift gets Hayden to **40 hours**. Can you give Hayden that shift without scheduling an extra person that evening?

### Start with one Thursday evening

On **Thu 13 Aug**, the store needs four people from 3 pm to 11 pm. Cameron and Taylor work in both plans. In the revised plan, Sam King and Hayden join them. Both plans cover the evening with 32 hours of work.

![Thu 13 Aug 2026. Both plans cover four retail positions. Hayden Anderson and Sam King replace Sam Brown and Quinn Scott in the revised plan.](docs/screenshots/retail-team.png)

### Now check both weeks

A simple swap could leave someone else short. I built the second plan by looking at everyone’s availability, skills and hours together. Compare the two rows for each week below. **Thu 13** changes from a day off to an evening shift, and several other shifts move too.

![Hayden’s August 2026 calendar. First plan covers Sat 8, Mon 10, Tue 11 and Wed 12. Revised plan covers Sat 8, Sun 9, Thu 13, Sat 15 and Sun 16.](docs/screenshots/hayden.png)

*Morning shifts run from 7 am to 3 pm. Evening shifts run from 3 pm to 11 pm.*

## Results

I tested both plans with **60 fictional employees** at a retail centre, a security tower, a warehouse and a campus. The first plan filled one opening at a time. The revised plan considered all four locations over the same two weeks.

| What the supervisor checks | First plan | Revised plan |
| :--- | ---: | ---: |
| Did every shift have enough people? | Yes | Yes |
| How many employees got their minimum hours? | 57 of 60 | **60 of 60** |
| How many overtime hours were needed? | 4 | **0** |
| How many hours did the team work? | 3,616 | 3,616 |
| What was the estimated labour cost? | $79,411.80 | $79,208.56 |

Hayden and two other part-time employees each gained one shift. The team worked the same total hours, and **estimated labour cost fell by $203.24** in this simulation.

### What a supervisor sees

**Excel · Who’s working tonight?** Find the Harbour Retail Center evening row under **Sat 8 Aug**. The store needs six people. Hayden is on the list. The yellow rows are overnight shifts.

![First week of the Excel schedule with days across the top and shifts down the left.](docs/screenshots/05a_printable_schedule_week1.png)

**Power BI · How busy is each location?** One person working one shift counts as one assignment. A store shift with six people counts as six. Of the 452 assignments across all four sites, the retail centre has the most at 128.

![Power BI compares the number of assignments at each site and shows zero overtime.](docs/screenshots/06_powerbi_scheduling_overview.png)

<details>
<summary><strong>Find an individual shift in Power BI</strong></summary>

A supervisor can filter by location, week, shift, role or employee. In the first row, Cameron Young starts at 7 am on **Mon 3 Aug** at Campus Facility Services.

![Power BI shift list with filters and a breakdown of hours by role.](docs/screenshots/07_powerbi_schedule_operations.png)

</details>

## Mathematical formulation

<details>
<summary><strong>How the models work, with Python and project files</strong></summary>

I used Google OR-Tools CP-SAT for both problems. For the weekly roster, the model chooses when shifts start and end and which task each person covers. For the four-site schedule, the shifts are fixed and the model chooses who works them.

In the Python example below, the last line requires the number of eligible employees selected for a shift to equal the requested headcount. For the Thursday evening example, that number is four.

![Python source showing the rule for assigning exactly the requested number of people to a shift.](docs/screenshots/coverage-rule.png)

| Model | Formulation | Code and data |
| :--- | :--- | :--- |
| Weekly roster | [Shift and activity rules](reports/activity_roster_formulation.md) | [Solver and verification](benchmark_case_study/) |
| Four-site schedule | [Staffing and hours](reports/mathematical_formulation.md) | [Python model](src/optimization_model.py) · [Data and walkthrough](docs/project-walkthrough.md) |

[Excel workbook](data/output/final_workforce_schedule_manager.xlsx) · [Power BI report](dashboards/workforce_scheduling_dashboard.pbix)

</details>

[Ayman Azad · All projects](https://github.com/aymanazad600)
