#include "mathdot_editor_run_snapshot.h"

#ifdef TOOLS_ENABLED
#include "core/config/engine.h"
#include "core/crypto/crypto.h"
#include "core/object/class_db.h"
#include "core/os/thread.h"
#include "core/templates/hash_set.h"
#include "editor/debugger/editor_debugger_node.h"
#include "editor/debugger/script_editor_debugger.h"
#include "editor/run/editor_run_bar.h"

void MathdotEditorRunSnapshot::_bind_methods() {
	ClassDB::bind_method(D_METHOD("capture"), &MathdotEditorRunSnapshot::capture);
}

Dictionary MathdotEditorRunSnapshot::capture() {
	ERR_FAIL_COND_V(!Thread::is_main_thread(), Dictionary());
	Dictionary result;
	result["ok"] = false;
	if (!Engine::get_singleton() || !Engine::get_singleton()->is_editor_hint()) {
		result["reason"] = "not an editor session";
		return result;
	}
	EditorRunBar *bar = EditorRunBar::get_singleton();
	EditorDebuggerNode *debugger = EditorDebuggerNode::get_singleton();
	if (!bar || !debugger) {
		result["reason"] = "editor unavailable";
		return result;
	}
	const int children = bar->get_tracked_child_count();
	const int tabs = debugger->get_debugger_count();
	if (children < 0 || children > 20 || tabs < 0 || tabs > 32) {
		result["reason"] = "snapshot bound";
		return result;
	}
	if (session.is_empty()) {
		Ref<Crypto> crypto(Crypto::create());
		if (crypto.is_null()) {
			result["reason"] = "session entropy unavailable";
			return result;
		}
		const PackedByteArray nonce = crypto->generate_random_bytes(16);
		if (nonce.size() != 16) {
			result["reason"] = "session entropy unavailable";
			return result;
		}
		session = String::hex_encode_buffer(nonce.ptr(), nonce.size());
	}

	Array instances;
	HashSet<uint64_t> seen;
	for (const ProcessID &pid : bar->get_tracked_child_pids()) {
		const uint64_t serial = bar->get_tracked_launch_serial(pid);
		if (serial == 0 || seen.has(serial)) {
			result["reason"] = "ambiguous tracked launch identity";
			return result;
		}
		seen.insert(serial);
		int matches = 0;
		bool breaked = false;
		for (int i = 0; i < tabs; i++) {
			ScriptEditorDebugger *dbg = debugger->get_debugger(i);
			if (dbg && dbg->is_session_active() && dbg->get_remote_process_id_for_observation() == pid) {
				matches++;
				breaked = dbg->is_breaked();
			}
		}
		if (matches > 1) {
			result["reason"] = "ambiguous debugger PID report";
			return result;
		}
		Dictionary row;
		row["id"] = session + ":" + String::num_uint64(serial);
		row["tracking"] = "editor_launch_record";
		row["debugger_status"] = matches == 1 ? "reported_pid_match" : "no_reported_pid_match";
		row["debugger_breaked"] = matches == 1 ? Variant(breaked) : Variant();
		instances.push_back(row);
	}
	if (instances.size() != children) {
		result["reason"] = "inconsistent launch count";
		return result;
	}
	result["ok"] = true;
	result["epoch"] = session;
	result["editor_playing"] = bar->is_playing();
	result["native_device_run"] = bar->is_running_natively();
	result["tracked_launch_count"] = children;
	result["instances"] = instances;
	return result;
}
#endif // TOOLS_ENABLED
