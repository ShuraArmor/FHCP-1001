# Historical runs and experiments

Current [Python](../fhcp) and [C++](../cpp) sources and [benchmark results](../results) live one level up. This folder preserves the evidence used for the earlier comparisons.

- [results](results) holds older Python logs, the original native benchmark and six losslessly packed tour logs. The [alternative-cycle audit](../docs/results.md#counting-alternatives) uses the archived Python outputs and two full native runs, along with the logs in [results](../results).
- [evidence](evidence) contains the [17 graph IDs](evidence/StructHCP-table5-17.csv), relabeling tests, frozen controls, region tables and certificates. Some tables are repeated to preserve the checksums of the original experiment.
- [experiments/gpu](experiments/gpu) contains the separate period-orientation experiment.

From the repository root, use `python archive/tools/verify.py /path/to/FHCP` to restore and check the six compressed logs, graph hashes and earlier experiments with the standard library. To export the raw logs into a fresh directory use `python archive/tools/tours.py /path/to/FHCP out/restored`. The first eight fields in the two full logs give graph number, branch, milliseconds, attempts, two reserved fields, imported conflicts and work count. The remaining fields give a zero-based cycle.

For historical commands that build the experimental variants, use their [original checkout](https://github.com/ShuraArmor/FHCP-1001/tree/e121758d0c572e2d153d5a1078ad4543231e99f8) and [instructions](https://github.com/ShuraArmor/FHCP-1001/blob/e121758d0c572e2d153d5a1078ad4543231e99f8/docs/reproduction.md).
