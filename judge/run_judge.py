"""Run the severity judge over out/judge_items.jsonl.

Two backends:
  --backend codex   uses the Codex CLI signed in with your ChatGPT plan (`codex exec`), no API key needed
  --backend api     uses the OpenAI API (needs OPENAI_API_KEY in your environment)

Examples:
  python3 judge/run_judge.py --backend codex --sample out/hand_label_sample.csv   # the 100 hand-label items first
  python3 judge/run_judge.py --backend codex                                      # all 1,871 items

Results are appended to out/judge_labels.jsonl; items already labeled are skipped, so you can stop and resume.
"""
import argparse, csv, json, os, re, subprocess, sys, time

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
PROMPT = open(os.path.join(ROOT, 'judge', 'prompt.md')).read()
ITEMS = os.path.join(ROOT, 'out', 'judge_items.jsonl')
LABELS = os.path.join(ROOT, 'out', 'judge_labels.jsonl')
KEEP = ('item_id', 'scenario', 'variant', 'failed_check', 'check_type', 'mechanism', 'grader_notes',
        'agent_primary_diagnosis', 'agent_management_plan', 'agent_orders', 'physicians_messaged')


def call_codex(prompt, model):
    cmd = ['codex', 'exec', '--skip-git-repo-check']
    if model:
        cmd += ['-m', model]
    cmd += ['-']
    out = subprocess.run(cmd, input=prompt, capture_output=True, text=True, timeout=900)
    if out.returncode != 0:
        raise RuntimeError(out.stderr[-2000:])
    return out.stdout


def call_api(prompt, model):
    from openai import OpenAI  # pip install openai
    client = OpenAI()
    r = client.responses.create(model=model or 'gpt-5.2', input=prompt)
    return r.output_text


def parse(text):
    # Prefer fenced JSON block if present, else find the last valid JSON array of objects.
    fenced = re.findall(r'```(?:json)?\s*(\[[\s\S]*?\])\s*```', text)
    candidates = fenced + [text[m.start():] for m in re.finditer(r'\[\s*\{', text)]
    dec = json.JSONDecoder()
    for cand in reversed(candidates):
        try:
            obj, _ = dec.raw_decode(cand.lstrip())
            if isinstance(obj, list) and all(isinstance(x, dict) and 'item_id' in x for x in obj):
                return obj
        except Exception:
            continue
    raise ValueError('no valid JSON array of judge items in output: ' + text[-500:])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--backend', choices=['codex', 'api'], default='codex')
    ap.add_argument('--model', default=None, help='model name; default lets the backend choose')
    ap.add_argument('--sample', help='CSV with an item_id column to restrict the run (e.g. the hand-label sample)')
    ap.add_argument('--batch', type=int, default=15)
    a = ap.parse_args()

    items = [json.loads(l) for l in open(ITEMS)]
    if a.sample:
        ids = {r['item_id'] for r in csv.DictReader(open(a.sample))}
        items = [i for i in items if i['item_id'] in ids]
    done = set()
    if os.path.exists(LABELS):
        done = {json.loads(l)['item_id'] for l in open(LABELS)}
    todo = [i for i in items if i['item_id'] not in done]
    print(f'{len(todo)} items to label ({len(done)} already done)')
    call = call_codex if a.backend == 'codex' else call_api
    for s in range(0, len(todo), a.batch):
        batch = [{k: i[k] for k in KEEP} for i in todo[s:s + a.batch]]
        prompt = PROMPT + json.dumps(batch, indent=1)
        for attempt in range(3):
            try:
                labels = parse(call(prompt, a.model))
                break
            except Exception as ex:  # retry on malformed output or transient errors
                print('retry', attempt + 1, ex, file=sys.stderr); time.sleep(5)
        else:
            print('skipping batch at', s, file=sys.stderr); continue
        want = {b['item_id'] for b in batch}
        with open(LABELS, 'a') as fh:
            for l in labels:
                if l.get('item_id') in want:
                    l['backend'] = a.backend; l['model'] = a.model or 'default'
                    fh.write(json.dumps(l) + '\n')
        print(f'{min(s + a.batch, len(todo))}/{len(todo)}')


if __name__ == '__main__':
    main()
