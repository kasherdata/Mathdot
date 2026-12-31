"use strict";
// Usage: node server.cjs <Mathdot program> <game folder> <drop folder>
// The person who starts it picks all three. A tool call names a file in the drop folder and nothing else on the computer.
const fs = require("node:fs"), path = require("node:path");
const { serve } = require("../mcp_stdio.cjs"), { Catalog, Refused } = require("./catalog.cjs");

const id = { type: "string", pattern: "^(model|texture|sound):[a-z][a-z0-9_]{0,47}$" };
const object = (properties, required) => ({ type: "object", properties, required, additionalProperties: false });

function makeTools(where) {
	const catalog = new Catalog(where);
	const careful = act => async args => {
		try { return await act(args); } catch (e) { if (e instanceof Refused) return e.answer; throw e; }
	};
	return [
		{ name: "asset_list", readOnly: true, description: "Files waiting in the drop folder, and every published version with its path, lasting ID and state (ready, changed, missing or not_imported).", inputSchema: object({}, []), run: careful(() => catalog.list()) },
		{ name: "asset_inspect", readOnly: true, description: "Loads one version in the engine and says what is in it, such as triangles, bones, animations and size. Takes the newest version if no number is given.", inputSchema: object({ id, number: { type: "integer", minimum: 1 } }, ["id"]), run: careful(a => catalog.inspect(a.id, a.number)) },
		{
			name: "asset_publish", description: "Copies a file from the drop folder into the game as a new version, imports it and loads it once. Answers when it is ready to use. Older versions, and scenes that use them, stay as they are.",
			inputSchema: object({ file: { type: "string", maxLength: 128, pattern: "^[^/\\\\:]+$" }, name: { type: "string", pattern: "^[a-z][a-z0-9_]{0,47}$" }, expected_revision: { type: "integer", minimum: 0, description: "The catalog's revision from asset_list." } }, ["file", "name", "expected_revision"]),
			run: careful(a => catalog.publish(a.file, a.name, a.expected_revision)),
		},
	];
}

if (require.main === module) {
	const [engine, project, drop] = process.argv.slice(2).map(p => path.resolve(p));
	if (process.argv.length !== 5 || !fs.existsSync(engine) || !fs.existsSync(path.join(project, "project.godot")) || !fs.existsSync(drop)) {
		console.error("Usage: node server.cjs <Mathdot program> <game folder> <drop folder>");
		process.exit(2);
	}
	serve({ name: "mathdot-assets", version: "1.0.0" }, makeTools({ engine, project, drop }));
}
module.exports = { makeTools };
