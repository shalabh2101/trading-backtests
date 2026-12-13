"""Convert a browser-pulled QC result (tool output file: [{type,text}] with a JSON string) into a QC-style backtest JSON.
Usage: python qc_pull_to_json.py tool_output.txt out.json"""
import json, sys
arr = json.load(open(sys.argv[1])); s = json.JSONDecoder().raw_decode(arr[0]["text"].strip())[0]
if isinstance(s, str): s = json.loads(s)
json.dump(s, open(sys.argv[2], 'w'))
print(s['name'], 'orders', len(s['orders']), 'non-filled', [(o['symbol']['value'], o['time'][:10]) for o in s['orders'].values() if o['status'] != 3])
