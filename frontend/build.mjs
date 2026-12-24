import {readFileSync, writeFileSync} from "node:fs";
import {stripTypeScriptTypes} from "node:module";
writeFileSync("../custom_components/river_monitor/frontend/frontend.js",
  stripTypeScriptTypes(readFileSync("src/index.ts","utf8")).split("\n").map(line=>line.trimEnd()).join("\n"));
