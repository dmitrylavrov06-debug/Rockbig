import subprocess
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

class HistoricalModelTest(unittest.TestCase):
    def test_prior_only_and_empty(self):
        html=(ROOT/"index.html").read_text()
        start=html.index("function avHistoricalModel(rows){")
        end=html.index("function renderAvHistoricalModel(rows){",start)
        code=html[start:end]+"""
const assert=require('node:assert/strict');
const rows=Array.from({length:12},(_,i)=>({observation_id:i+1,multiplier:i+1,observed_at:'2026-12-08T00:00:00Z'})).reverse();
const result=avHistoricalModel(rows);
assert.equal(result.entries.length,2);
assert.equal(result.entries[0].id,11);
assert.equal(result.entries[0].estimate,7);
assert.equal(result.entries[0].actual,11);
assert.equal(result.entries[1].estimate,8);
assert.equal(result.mae,4);
assert.equal(result.baselineMae,5.5);
const changed=rows.map(r=>r.observation_id===11?{...r,multiplier:100}:r);
assert.equal(avHistoricalModel(changed).entries[0].estimate,7);
assert.equal(avHistoricalModel(changed).entries[0].actual,100);
assert.equal(avHistoricalModel(rows.slice(0,10)).entries.length,0);
assert.equal(avHistoricalModel([]).mae,null);
assert.equal(avHistoricalModel([rows[0],rows[0],...rows.slice(1)]).entries.length,0);
assert.equal(avHistoricalModel(rows.map(r=>({...r,multiplier:2}))).mae,0);
"""
        subprocess.run(["node","-e",code],check=True)

if __name__=="__main__":
    unittest.main()
