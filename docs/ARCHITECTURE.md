# River Monitor

Each entry owns state listeners, independent polling timers and a push coordinator. Selected local sources override network inputs. Public requests contain fixed station identifiers only. Data adapters handle transport errors individually. Pure parsers and calibration live in logic.py. Registry identities derive from entry ID and metric. The browser joins metrics by station, creates charts lazily and delegates storage to Recorder.
