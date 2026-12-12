# TrackCal at work: the simulated pilot (Phase 24)

12 December 2026. Phase 24's test: **"One pilot company with 20 staff for a month."**

**Target, set before building:** for a company of 20 people over 30 days, every person's daily points, the team challenge standings and every weekly company and team figure match a count done by hand, with no exceptions. No group of fewer than 5 people ever shows a figure, and nothing an admin sees carries anyone's own numbers.

**The real test has not happened yet.** That needs a real company with 20 staff using the app for a month, which needs partner and company agreements and a legal review first. Until then this simulated pilot checks the rules and the privacy. It cannot show whether people enjoy it or keep using it. The public accuracy record lists this row as "simulated" and "target not met" until the real pilot runs.

## How it was tested

`backend/scripts/work_pilot_bench.py` creates a company in the test database:
- 20 staff in 4 teams: Sales 6, Engineering 6, Support 5 and Design 3;
- in India (Asia/Kolkata);
- 30 days, from 10 November to 9 December 2026.

Each person follows a written plan, chosen to include the cases that are easy to get wrong:

- **Steps.** Three in four people carry a phone that counts steps (3,000 to 14,700 a day, with a day off each week). One in four types 9,000 steps by hand every day. Typed steps must earn nothing.
- **Workouts.** Workouts of 25 to 45 minutes count. Workouts of 8 minutes are too short for points, but their minutes still count as active.
- **A very long workout.** One 240-minute session counts as 180 minutes, the same cap challenges use.
- **GPS.** Half the staff do GPS walks and runs of 2.5 to 5.9 km.
- **Counting twice.** On one day, a workout was recorded inside a GPS run. It must be counted once.
- **A small team.** Design has 3 people, below the group size of 5. It must never appear in a figure or a standing.

The expected results are worked out by hand from the plan: plain sums, without the app's code. They are then compared with what the app gives:

1. points for every person on every day (600 person-days);
2. the standings of a 30-day team challenge, on active minutes and on steps;
3. the company figure and each team's figure for each of the last 4 weeks: people, active people, active minutes, workouts and steps per person;
4. the privacy checks;
5. that settling pays the last 7 finished days once and never twice.

A test (`tests/test_partners.py`) runs the benchmark on every build.

## Results

| Check | Agree | Target |
|---|---|---|
| Daily points | **600 of 600 (100%)** | 100%: met |
| Team standings (active minutes, steps) | **2 of 2** | 2 of 2: met |
| Weekly company and team figures | **20 of 20 (100%)** | 100%: met |
| Design (3 people) never shown in the report or standings | yes | yes |
| Every figure shown comes from 5 or more people | yes | yes |
| Admin answer holds only name, team, role and join date | yes | yes |
| A day is paid once, never twice | yes | yes |

## Weak spots

- **Simulated, not lived.** The plan is regular, while real weeks are not. A real pilot is still needed to see whether people join, keep their phone syncing and find the team challenges motivating.
- **Averages can move with membership.** A team's weekly average uses the people in the team on the day the report is read. If someone joins or leaves mid-week, last week's figure can shift a little.
- **Small groups.** Even with 5 or more, a person who knows everyone else's numbers could work out the last one. Rounding (minutes to 5, steps to 100) makes this harder but not impossible. The app does not yet warn admins about this. A note in the company terms should ask them not to.
- **Phone steps depend on the phone.** Health Connect step counts differ between phones. Points count the phone's number as it is.
- **Partner offers are samples.** No partner has signed yet. Every offer is marked "Sample", and its codes are for testing only.

## Still to do (owner)

- Partner agreements and a legal review of the company and partner terms, including a data processing agreement with each company.
- One real company of 20 staff for a month, then this page updated with what happened.
- Turn on `FEATURE_REWARDS` and `FEATURE_WORK` once these are in place.
