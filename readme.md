# plenty_plan

Generates a list of best fitting host configs for maximum watts allowed to spend.


## setup
    
Install all requirements to a new virtual environment:

    python -m venv env
    . env/bin/activate

    # or, if you use fish
    . env/bin/activate.fish

    pip install -e .[dev]

    
Then, copy `.env.dist` to `.env` and edit according to your needs

You will also need to setup a list of hosts. Create a file `hostlist.txt` to include all your condor EPs. One host per line, as in `hostlist.txt.dist`.

These hosts will need to have benchmark results which then will be used to generate your cluster state. `plenty-plan` fetches these from `BENCHMARK_URL`. You can have a look at the results at `https://rf20.pages.desy.de/benchmark_wrapper/raw/hs23_benchmarks_latest.csv` for the format.
It is recommended to have benchmark results of all nodes for the `ondemand` and `powersave` cpu governors.


## usage

Run `plenty_plan plan --ansible` to generate output that is usable as an ansible inventory.

For a more permanent installation, it is recommended to run this tool as a systemd unit. Example unit files can be found in `systemd_units/`.


## adding new policies

New policies can be added to `src/plan.py`.

What essentially is needed, is a dictionary to give to `to_ansible_dict()` (to be found in `src/plan.py`), which has the keys `hosts_up` and `hosts_down`, each containing a list of dictionaries (one per host), containing the keys `hostname`, `cpu_governor` and `condor_start_condtion`.

An example dictionary could look like this:

```json
result = {
    "hosts_up": [
        {
            "hostname": "host_1",
            "cpu_governor": "ondemand",
            "condor_start_condition": "true"
        },
        {
            "hostname": "host_2",
            "cpu_governor": "powersave",
            "condor_start_condition": "Target.JobRuntime < 500"
        }
    ],
    "hosts_down": [
        {
            "hostname": "host_3",
            "cpu_governor": "",
            "condor_start_condition": ""
        }
    ]
}
```

A good place to look at for an example is the `all_up_ondemand` policy, which is built around a function that gets the benchmark results as an argument, and just builds a list of hosts based on this. A bit more involved is the `renewable` policy, which takes the forecast into account as well.


