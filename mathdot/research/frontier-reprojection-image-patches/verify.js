// Run with node verify.js from this research directory.
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const savedText = fs.readFileSync(path.join(__dirname, 'results.json'), 'utf8');
const saved = JSON.parse(savedText);
const identities = JSON.parse(fs.readFileSync(path.join(__dirname, 'identity_masks.json'), 'utf8'));
const args = process.argv.slice(2);
assert.ok(args.length === 0 || (args.length === 1 && args[0] === '--strict'), 'use no arguments or --strict');

const ABS_TOLERANCE = 1e-13;
const REL_TOLERANCE = 1e-12;

function metricPath(path) {
    const key = path.join('/');
    return /^baseTrain\/(ss|rms)$/.test(key) ||
        /^(train|heldout)\/[^/]+\/total\/(ss|rms)$/.test(key) ||
        /^(train|heldout)\/[^/]+\/families\/[0-9]+\/ss$/.test(key);
}

// Identical shape, parameters, counts, labels, and all other values.
// Only explicit nonnegative finite floating metrics get a numerical tolerance.
function compareSaved(actual, expected, path = [], stats = { roundedMetrics: 0, maxAbsoluteDelta: 0 }) {
    const fail = () => { throw Error('Saved result mismatch: ' + path.join('/')); };
    if (metricPath(path)) {
        if (typeof actual !== 'number' || typeof expected !== 'number' ||
            !Number.isFinite(actual) || !Number.isFinite(expected) || actual < 0 || expected < 0) fail();
        const delta = Math.abs(actual - expected);
        const tolerance = ABS_TOLERANCE + REL_TOLERANCE * Math.max(Math.abs(actual), Math.abs(expected));
        if (delta > tolerance) fail();
        if (delta !== 0) {
            ++stats.roundedMetrics;
            stats.maxAbsoluteDelta = Math.max(stats.maxAbsoluteDelta, delta);
        }
        return stats;
    }
    if (actual === null || expected === null || typeof actual !== 'object' || typeof expected !== 'object') {
        if (!Object.is(actual, expected)) fail();
        return stats;
    }
    if (Array.isArray(actual) !== Array.isArray(expected)) fail();
    const ak = Object.keys(actual).sort(), ek = Object.keys(expected).sort();
    if (ak.length !== ek.length || ak.some((v, i) => v !== ek[i])) fail();
    if (Array.isArray(actual) && actual.length !== expected.length) fail();
    for (const k of ak) compareSaved(actual[k], expected[k], [...path, k], stats);
    return stats;
}

function mask(rows, predicate) {
    let out = '';
    for (let i = 0; i < rows.length; i += 4) {
        let bits = 0;
        for (let j = 0; j < 4 && i + j < rows.length; ++j) {
            if (predicate(rows[i + j])) bits |= 1 << j;
        }
        out += bits.toString(16);
    }
    return out;
}
const passes = (x, p) =>
    x.photo <= p.photo && x.fb <= p.fb && x.cycle <= p.cycle &&
    x.rank >= p.rank && x.minEig >= p.minEig;

function identityMasks(result, train, heldout) {
    const out = { format: 'low-bit-first-nibble-order', splits: {} };
    for (const [split, rows] of Object.entries({ train, heldout })) {
        const m = { length: rows.length, good: mask(rows, x => x.good), accepted: {} };
        for (const [name, params] of Object.entries(result.methods)) {
            m.accepted[name] = mask(rows, x => passes(x, params));
        }
        out.splits[split] = m;
    }
    return out;
}

function clone(x) { return JSON.parse(JSON.stringify(x)); }
function mustRefuse(fn) {
    let refused = false;
    try { fn(); } catch (_) { refused = true; }
    if (!refused) throw Error('Negative verifier control unexpectedly accepted');
}
function compareControls(saved, identities) {
    let x = clone(saved);
    ++x.train.both.total.ag;
    mustRefuse(() => compareSaved(x, saved));
    x = clone(saved);
    x.methods.both.rank += .005;
    mustRefuse(() => compareSaved(x, saved));
    x = clone(saved);
    x.heldout.both.total.ss += 1e-4 * Math.max(1, Math.abs(x.heldout.both.total.ss));
    mustRefuse(() => compareSaved(x, saved));
    x = clone(saved);
    x.heldout.both.total.rms += 1e-4;
    mustRefuse(() => compareSaved(x, saved));
    x = clone(saved);
    x.train.basic.families[0].ss = -1e-16;
    mustRefuse(() => compareSaved(x, saved));
    x = clone(saved);
    x.heldout.both.total.rms += 1e-14;
    compareSaved(x, saved);

    // Swap two sample membership bits, preserving the number of accepted rows.
    // Exact mask comparison must reject even though aggregate count is unchanged.
    const y = clone(identities);
    const original = y.splits.train.accepted.both;
    const digits = Array.from(original, v => parseInt(v, 16));
    let one = -1, zero = -1;
    for (let i = 0; i < y.splits.train.length; ++i) {
        if (digits[Math.floor(i / 4)] & (1 << (i % 4))) {
            if (one < 0) one = i;
        } else if (zero < 0) zero = i;
    }
    if (one < 0 || zero < 0) throw Error('Identity fixture lacks both bit values');
    digits[Math.floor(one / 4)] ^= 1 << (one % 4);
    digits[Math.floor(zero / 4)] ^= 1 << (zero % 4);
    y.splits.train.accepted.both = digits.map(v => v.toString(16)).join('');
    mustRefuse(() => compareSaved(y, identities));
}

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
compareControls(saved, identities);
const numeric = compareSaved(clone(result), saved);
assert.deepEqual(identityMasks(result, train, heldout), identities);
if (args[0] === '--strict') assert.equal(JSON.stringify(result, null, 2) + '\n', savedText, 'strict serialized result mismatch');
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
console.log('OK. Exact grid, counts, 10,001 quotas, synthetic membership masks, both cohorts, training minima, and negative controls.');
console.log('Floating metric differences within tolerance: ' + numeric.roundedMetrics + '; max absolute delta: ' + numeric.maxAbsoluteDelta);
