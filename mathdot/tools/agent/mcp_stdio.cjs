"use strict";
// A small MCP server over standard input and output, for tools that a person starts on their own computer.
// Protocol: https://modelcontextprotocol.io/specification/2025-06-18/basic/transports
const readline = require("node:readline");
const VERSION = "2025-06-18", MAX_LINE = 1 << 20;

const isObject = v => v !== null && typeof v === "object" && !Array.isArray(v);

// The part of JSON Schema that the tools use. Returns what is wrong, or an empty string.
function check(schema, value, at = "arguments") {
	if (schema.oneOf) {
		const wrong = schema.oneOf.map(s => check(s, value, at));
		return wrong.includes("") ? "" : `${at} fits none of the allowed forms (${wrong.join("; ")})`;
	}
	if (schema.const !== undefined) return value === schema.const ? "" : `${at} must be ${JSON.stringify(schema.const)}`;
	if (schema.enum) return schema.enum.includes(value) ? "" : `${at} must be one of ${schema.enum.join(", ")}`;
	switch (schema.type) {
		case "object": {
			if (!isObject(value)) return `${at} must be an object`;
			for (const key of schema.required || []) if (!Object.hasOwn(value, key)) return `${at}.${key} is missing`;
			for (const key of Object.keys(value)) {
				const known = schema.properties && Object.hasOwn(schema.properties, key);
				if (!known && schema.additionalProperties === false) return `${at}.${key} is not known`;
				const wrong = known ? check(schema.properties[key], value[key], `${at}.${key}`) : "";
				if (wrong) return wrong;
			}
			return "";
		}
		case "array": {
			if (!Array.isArray(value)) return `${at} must be a list`;
			if (value.length < (schema.minItems ?? 0) || value.length > (schema.maxItems ?? Infinity)) return `${at} has a wrong length`;
			for (let i = 0; i < value.length; i++) {
				const wrong = schema.items ? check(schema.items, value[i], `${at}[${i}]`) : "";
				if (wrong) return wrong;
			}
			return "";
		}
		case "string":
			if (typeof value !== "string") return `${at} must be text`;
			if (value.length > (schema.maxLength ?? Infinity)) return `${at} is too long`;
			return schema.pattern && !new RegExp(schema.pattern).test(value) ? `${at} must match ${schema.pattern}` : "";
		case "boolean":
			return typeof value === "boolean" ? "" : `${at} must be true or false`;
		case "integer":
		case "number":
			if (typeof value !== "number" || !Number.isFinite(value) || (schema.type === "integer" && !Number.isSafeInteger(value))) return `${at} must be a${schema.type === "integer" ? " whole" : ""} number`;
			return value < (schema.minimum ?? -Infinity) || value > (schema.maximum ?? Infinity) ? `${at} is out of range` : "";
	}
	return "";
}

// tools: [{ name, description, inputSchema, readOnly, run: async arguments => result }]
function makeHandler(info, tools) {
	let ready = false;
	return async message => {
		const has = isObject(message) && Object.hasOwn(message, "id");
		const id = has && (typeof message.id === "string" || Number.isSafeInteger(message.id)) ? message.id : null;
		const fail = (code, text) => ({ jsonrpc: "2.0", id, error: { code, message: text } });
		if (!isObject(message) || message.jsonrpc !== "2.0" || typeof message.method !== "string" || (has && id === null)) return fail(-32600, "Invalid request");
		if (!has) return null; // Notifications never run a tool.
		const params = message.params ?? {};
		const done = result => ({ jsonrpc: "2.0", id, result });
		switch (message.method) {
			case "initialize":
				ready = true;
				return done({ protocolVersion: VERSION, capabilities: { tools: {} }, serverInfo: info });
			case "ping":
				return done({});
			case "tools/list":
				return done({ tools: tools.map(t => ({ name: t.name, description: t.description, inputSchema: t.inputSchema, annotations: { readOnlyHint: !!t.readOnly } })) });
			case "tools/call": {
				if (!ready) return fail(-32000, "Initialize first");
				const tool = isObject(params) && tools.find(t => t.name === params.name);
				if (!tool) return fail(-32602, "Unknown tool");
				const wrong = check(tool.inputSchema, params.arguments ?? {});
				let result;
				try {
					result = wrong ? { ok: false, reason: "arguments", detail: wrong } : await tool.run(params.arguments ?? {});
				} catch (e) {
					result = { ok: false, reason: "tool_failed", detail: String(e.message).slice(0, 2000) };
				}
				return done({ content: [{ type: "text", text: JSON.stringify(result) }], structuredContent: result, isError: result.ok !== true });
			}
		}
		return fail(-32601, "Method not found");
	};
}

function serve(info, tools) {
	const handle = makeHandler(info, tools);
	readline.createInterface({ input: process.stdin, crlfDelay: Infinity }).on("line", async line => {
		let message;
		try {
			if (line.length > MAX_LINE) throw Error("too long");
			message = JSON.parse(line);
		} catch {
			message = null;
		}
		const answer = await handle(message);
		if (answer) process.stdout.write(JSON.stringify(answer) + "\n");
	});
}

module.exports = { check, makeHandler, serve };
