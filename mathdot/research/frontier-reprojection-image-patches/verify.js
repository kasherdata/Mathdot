// Run with node verify.js from this research directory.
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const saved = JSON.parse(fs.readFileSync(path.join(__dirname, 'results.json'), 'utf8'));
const goal = saved.baseTrain.ag;
assert.ok(20 * saved.target >= 19 * goal, 'published quota falls below 95%');
assert.ok(20 * (saved.target - 1) < 19 * goal, 'quota must be minimal');

const { evaluate, minimumCount, retention } = require('./benchmark.js');
for (let n = 0; n <= 10000; ++n) {
    const target = minimumCount(n);
    assert.ok(Number.isSafeInteger(target));
    assert.ok(20 * (target - 1) < 19 * n && 19 * n <= 20 * target);
}

// Equal counts can hide the loss of a previously accepted match.
const mock = [{ good: true, photo: 0, fb: 1 }, { good: true, photo: 1, fb: 0 }]
    .map(x => ({ ...x, cycle: 0, rank: 1, minEig: 1 }));
const a = { fb: 1, photo: 0, cycle: Infinity, rank: 0, minEig: 0 };
assert.equal(retention(mock, a, { ...a, fb: 0, photo: 1 }), 0);
assert.equal(retention(mock, a, a), 1);

const { result, train, heldout } = evaluate();
assert.deepEqual(JSON.parse(JSON.stringify(result)), saved);
const passes = (x, p) =>
    x.photo <= p.photo && x.fb <= p.fb && x.cycle <= p.cycle &&
    x.rank >= p.rank && x.minEig >= p.minEig;
for (const [split, rows] of Object.entries({ train, heldout })) {
    const goodBefore = rows.filter(x => x.good && passes(x, result.methods.basic));
    for (const [name, params] of Object.entries(result.methods)) {
        const group = result[split][name];
        const shared = goodBefore.filter(x => passes(x, params)).length;
        assert.equal(shared, group.retainedGood);
        const selected = rows.filter(x => passes(x, params));
        assert.equal(selected.filter(x => x.good).length, group.total.ag);
        assert.equal(selected.filter(x => !x.good).length, group.total.aw);
        if (split === 'train') {
            assert.ok(group.total.ag >= saved.target, name);
            if (name !== 'bothCount') assert.ok(shared >= saved.target, name);
        }
    }
}
console.log('OK. Saved grid, 10,001 quotas, sample identity, both cohorts and training minima.');
