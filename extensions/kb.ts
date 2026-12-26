import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";

const root = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const sessionStart = resolve(root, "hooks", "session_start.py");
const afterEdit = resolve(root, "hooks", "after_edit.py");

export default function kbExtension(pi: ExtensionAPI) {
	let announce = true;

	pi.on("session_start", async () => {
		announce = true;
	});

	pi.on("session_compact", async () => {
		announce = true;
	});

	pi.on("before_agent_start", async (event, ctx) => {
		if (!announce || event.messageType !== "user") return;
		announce = false;
		const r = await pi.exec("python3", [sessionStart, ctx.cwd], { timeout: 10000 });
		const text = r.stdout.trim();
		if (r.code !== 0 || !text) return;
		return { message: { customType: "kb-knowledge-base", content: text, display: false } };
	});

	pi.on("tool_result", async (event, ctx) => {
		if (event.toolName !== "edit" && event.toolName !== "write") return;
		const path = (event.input as { path?: string }).path;
		if (!path) return;
		const r = await pi.exec("python3", [afterEdit, resolve(ctx.cwd, path)], { timeout: 30000 });
		const text = r.stderr.trim();
		if (r.code !== 2 || !text) return;
		return { content: [...event.content, { type: "text" as const, text }] };
	});
}
