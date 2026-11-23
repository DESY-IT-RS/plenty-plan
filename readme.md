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

run `plenty_plan plan --ansible` to generate output that is usable as an ansible inventory.


