"use strict";
// Usage: node server.cjs <Mathdot program> <game folder>
// The person who starts it picks the game. Nothing in a tool call can name a file, a script or a program.
const fs = require("node:fs"), path = require("node:path");
const { serve } = require("../mcp_stdio.cjs"), session = require("./session.cjs");

const relation = { enum: ["==", "!=", "<", "<=", ">", ">="] }, name = { type: "string", maxLength: 64 };
const value = { oneOf: [{ type: "number" }, { type: "boolean" }, { type: "string", maxLength: 256 }, { type: "array", minItems: 2, maxItems: 3, items: { type: "number" } }] };
const ticks = { type: "integer", minimum: 1, maximum: 36000 };
const step = (properties, optional = []) => ({ type: "object", properties, required: Object.keys(properties).filter(k => !optional.includes(k)), additionalProperties: false });
const plan = {
	steps: {
		type: "array", minItems: 1, maxItems: 500, description: "Played in order. The first one that fails ends the run.",
		items: {
			oneOf: [
				step({ act: name, with: { type: "object" } }, ["with"]),
				step({ wait: ticks }),
				step({ expect: name, is: relation, value }),
				step({ expect: name, is: { const: "near" }, value, within: { type: "number", minimum: 0 } }),
				step({ until: name, is: relation, value, within: ticks }),
				step({ checkpoint: name }),
				step({ restore: name }),
				step({ restart: { const: true } }),
			],
		},
	},
	seed: { type: "integer", minimum: 0, maximum: 0xffffffff },
	max_ticks: ticks,
	expected_revision: { type: "string", pattern: "^[0-9a-f]{32}$", description: "From game_describe. The run is refused if the game's files have changed since." },
};

function makeTools(where) {
	const current = async (args, play) => {
		const before = session.revision(where.project);
		if (args.expected_revision && args.expected_revision !== before) return { ok: false, reason: "game_changed", revision: before };
		const result = await play();
		const after = session.revision(where.project);
		return after === before ? { ...result, revision: before } : { ...result, ok: false, reason: "game_changed_while_playing", revision: after };
	};
	return [
		{ name: "game_describe", readOnly: true, description: "What this game lets a test do and see, and the state right after it starts.", inputSchema: step({}), run: args => current(args, () => session.run(where, { describe: true })) },
		{ name: "game_play", readOnly: true, description: "Starts the game fresh, plays the steps and stops it. Saves of the player are not touched.", inputSchema: { type: "object", properties: plan, required: ["steps"], additionalProperties: false }, run: args => current(args, () => session.run(where, args)) },
		{ name: "game_repeat", readOnly: true, description: "Plays the same steps several times at once and reports the first tick at which the runs differ.", inputSchema: { type: "object", properties: { ...plan, runs: { type: "integer", minimum: 2, maximum: 4 } }, required: ["steps", "runs"], additionalProperties: false }, run: args => current(args, () => session.repeat(where, args, args.runs)) },
	];
}

if (require.main === module) {
	const [engine, project] = process.argv.slice(2).map(p => path.resolve(p));
	if (process.argv.length !== 4 || !fs.existsSync(engine) || !fs.existsSync(path.join(project, "project.godot"))) {
		console.error("Usage: node server.cjs <Mathdot program> <game folder>");
		process.exit(2);
	}
	serve({ name: "mathdot-game-test", version: "1.0.0" }, makeTools({ engine, project }));
}
module.exports = { makeTools };
