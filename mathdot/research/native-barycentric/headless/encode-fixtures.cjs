// stdin: exact oracle generator JSON; stdout: one 36-row raw-bit shard.
const fs = require("node:fs");
const shard = Number(process.argv[2]);
if (!Number.isInteger(shard) || shard < 0 || shard > 3) throw Error("expected shard 0..3");
const fixtures = JSON.parse(fs.readFileSync(0, "utf8"));
if (fixtures.length !== 144) throw Error("expected 144 fixtures");
function hex(nums) {
	const b = Buffer.alloc(nums.length * 8);
	nums.forEach((x, i) => b.writeDoubleLE(x, i * 8));
	return b.toString("hex");
}
console.log(JSON.stringify(fixtures.slice(shard * 36, (shard + 1) * 36).map((q, j) => ({
	id: shard * 36 + j, family: q.f, precision: q.precision,
	valid: q.ref !== null, points: hex(q.points),
	lo: q.ref ? hex(q.ref.map(v => v[0])) : "",
	hi: q.ref ? hex(q.ref.map(v => v[1])) : ""
}))));
