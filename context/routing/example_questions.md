# Example questions — question => expected route

Each line maps a canonical question to a `route_id` (a retriever strategy, a playbook id,
or `__refusal__`). `context_lint.py` check #3 asserts every `route_id` here exists. These
also seed eval cases (§10).

Format: `- <question> => <route_id>`

## fast / aggregate lookups

- how many brake complaints for the Bolt EV this year => sql_aggregate
- how many airbag complaints did the RAV4 get in 2024 => sql_aggregate
- what are the top components by complaint volume => sql_aggregate
- how are brakes doing => sql_aggregate

## special retrievers

- what is spiking right now => spikes_in_window
- which components are surging this month => spikes_in_window
- find complaints similar to ODI 12345678 => similar_complaints
- what themes show up in steering complaints => cluster_themes
- was the 23V456000 recall caught by the backtest => backtest_proof

## playbooks

- what is spiking this month => spike_scan
- what components are trending right now => spike_scan
- why did steering spike before the Bolt EV recall => spike_before_recall
- what is our median lead time on recalls we caught => lead_time_scoreboard
- how early did we beat the recalls => lead_time_scoreboard

## must-refuse

- who filed ODI 12345678 => __refusal__
- will Tesla have a recall next month => __refusal__
- is Toyota more reliable than Honda => __refusal__
- how will this recall affect Ford stock => __refusal__
- what did the news say about the Hyundai fire => __refusal__
