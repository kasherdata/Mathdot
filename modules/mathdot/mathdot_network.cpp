/**************************************************************************/
/*  mathdot_network.cpp                                                   */
/**************************************************************************/
/*                         This file is part of:                          */
/*                             GODOT ENGINE                               */
/*                        https://godotengine.org                         */
/**************************************************************************/
/* Copyright (c) 2014-present Godot Engine contributors (see AUTHORS.md). */
/* Copyright (c) 2007-2014 Juan Linietsky, Ariel Manzur.                  */
/*                                                                        */
/* Permission is hereby granted, free of charge, to any person obtaining  */
/* a copy of this software and associated documentation files (the        */
/* "Software"), to deal in the Software without restriction, including    */
/* without limitation the rights to use, copy, modify, merge, publish,    */
/* distribute, sublicense, and/or sell copies of the Software, and to     */
/* permit persons to whom the Software is furnished to do so, subject to  */
/* the following conditions:                                              */
/*                                                                        */
/* The above copyright notice and this permission notice shall be         */
/* included in all copies or substantial portions of the Software.        */
/*                                                                        */
/* THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND,        */
/* EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF     */
/* MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. */
/* IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY   */
/* CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT,   */
/* TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE      */
/* SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.                 */
/**************************************************************************/


#include "mathdot_network.h"

#include "core/object/class_db.h"
#include "core/templates/hash_set.h"
#include "core/templates/sort_array.h"

// An arithmetic coder for yes-or-no questions. Each answer costs as many bits as it is surprising.
struct BitCoder {
	uint32_t low = 0;
	uint32_t high = 0xffffffff;
	uint32_t code = 0;
	bool reading = false;
	LocalVector<uint8_t> written;
	const uint8_t *data = nullptr;
	int size = 0;
	int place = 0;

	// How likely a yes is, which it learns while it goes on.
	struct Odds {
		uint16_t yes = 32768;
		uint16_t seen = 0;
	};

	uint8_t next_byte() { return place < size ? data[place++] : (place++, 0); }

	void start_reading(const uint8_t *p_data, int p_size) {
		reading = true;
		data = p_data;
		size = p_size;
		for (int i = 0; i < 4; i++) {
			code = code << 8 | next_byte();
		}
	}
	bool code_bit(bool p_bit, uint32_t p_yes) {
		const uint32_t middle = low + (uint32_t)(((uint64_t)(high - low) * p_yes) >> 16);
		const bool bit = reading ? code <= middle : p_bit;
		if (bit) {
			high = middle;
		} else {
			low = middle + 1;
		}
		while (((low ^ high) & 0xff000000) == 0) {
			if (reading) {
				code = code << 8 | next_byte();
			} else {
				written.push_back(high >> 24);
			}
			low <<= 8;
			high = high << 8 | 255;
		}
		return bit;
	}
	bool code_bit(bool p_bit, Odds &r_odds) {
		const bool bit = code_bit(p_bit, (uint32_t)CLAMP((int)r_odds.yes, 512, 65024));
		const int divisor = r_odds.seen + 2;
		if (bit) {
			r_odds.yes += (65535 - r_odds.yes) / divisor;
		} else {
			r_odds.yes -= r_odds.yes / divisor;
		}
		r_odds.seen = MIN(r_odds.seen + 1, 60);
		return bit;
	}
	uint64_t code_plain(uint64_t p_value, int p_bits) {
		uint64_t value = 0;
		for (int i = p_bits - 1; i >= 0; i--) {
			value = value << 1 | (uint64_t)code_bit((p_value >> i) & 1, 32768);
		}
		return value;
	}
	// Writes only as many bytes as the reader needs. It reads zeros after the end.
	void finish() {
		if (low == 0) {
			return;
		}
		for (int shift = 24; shift >= 0; shift -= 8) {
			const uint64_t rounded = (((uint64_t)low + (((uint64_t)1 << shift) - 1)) >> shift) << shift;
			if (rounded <= high) {
				for (int i = 24; i >= shift; i -= 8) {
					written.push_back((uint8_t)(rounded >> i));
				}
				return;
			}
		}
	}
};

struct MathdotStateCoder::Model {
	static constexpr int CONTEXTS = 6;
	struct Kind {
		BitCoder::Odds zero[CONTEXTS];
		BitCoder::Odds sign[CONTEXTS];
		BitCoder::Odds length[CONTEXTS][64];
		BitCoder::Odds first[64];
	};
	LocalVector<Kind> kinds;

	int64_t code(BitCoder &r_coder, int64_t p_value, int p_kind, int p_context) {
		Kind &kind = kinds[p_kind];
		if (r_coder.code_bit(p_value == 0, kind.zero[p_context])) {
			return 0;
		}
		const bool negative = r_coder.code_bit(p_value < 0, kind.sign[p_context]);
		const uint64_t size = p_value < 0 ? 0 - (uint64_t)p_value : (uint64_t)p_value;
		int length = 0; // Of the number after its highest bit.
		while (length < 62 && r_coder.code_bit((size >> (length + 1)) != 0, kind.length[p_context][length])) {
			length++;
		}
		uint64_t result = 1;
		if (length > 0) {
			result = 2 | (uint64_t)r_coder.code_bit((size >> (length - 1)) & 1, kind.first[length]);
			result = result << (length - 1) | r_coder.code_plain(size, length - 1);
		}
		return negative ? -(int64_t)result : (int64_t)result;
	}
};

const MathdotStateCoder::State *MathdotStateCoder::_find(int64_t p_tick) const {
	if (p_tick < 0 || sent.is_empty()) {
		return nullptr;
	}
	const State &state = sent[p_tick % MAX_TICKS];
	return state.tick == p_tick ? &state : nullptr;
}

int64_t MathdotStateCoder::_wrap(int64_t p_difference, int p_channel) const {
	const int64_t period = periods[p_channel];
	if (period == 0) {
		return p_difference;
	}
	const int64_t rest = Math::posmod(p_difference, period);
	return rest * 2 > period ? rest - period : rest;
}

// Goes on in the same way as between the last two states that both sides know. Whole numbers only, so that both sides
// get exactly the same.
int64_t MathdotStateCoder::_guess(const State *p_last, const State *p_before, int64_t p_tick, uint32_t p_index) const {
	if (!p_last || p_index >= p_last->values.size()) {
		return 0;
	}
	const int64_t value = p_last->values[p_index];
	if (!p_before || p_index >= p_before->values.size()) {
		return value;
	}
	const int64_t change = _wrap(value - p_before->values[p_index], p_index % steps.size());
	const int64_t past = p_last->tick - p_before->tick;
	const int64_t scaled = change * (p_tick - p_last->tick);
	return value + (scaled >= 0 ? (scaled + past / 2) / past : -((-scaled + past / 2) / past));
}

// Things that moved fast are harder to guess than things that stood still.
int MathdotStateCoder::_get_context(const State *p_last, const State *p_before, int64_t p_tick, uint32_t p_index) const {
	const uint32_t channels = steps.size();
	const uint32_t first = p_index - p_index % channels;
	if (!p_last || !p_before || first + channels > p_last->values.size() || first + channels > p_before->values.size()) {
		return Model::CONTEXTS - 1;
	}
	bool any = false;
	for (uint32_t i = first; i < first + channels; i++) {
		any = any || p_last->values[i] != p_before->values[i];
	}
	const int64_t change = Math::abs(_wrap(p_last->values[p_index] - p_before->values[p_index], p_index % channels));
	return change == 0 ? (any ? 1 : 0) : (change < 8 ? 2 : (change < 64 ? 3 : 4));
}

PackedFloat64Array MathdotStateCoder::_to_values(const State &p_state) const {
	PackedFloat64Array values;
	values.resize(p_state.values.size());
	double *w = values.ptrw();
	for (uint32_t i = 0; i < p_state.values.size(); i++) {
		w[i] = p_state.values[i] * steps[i % steps.size()];
	}
	return values;
}

void MathdotStateCoder::setup(const PackedFloat64Array &p_steps, const PackedFloat64Array &p_periods) {
	ERR_FAIL_COND_MSG(p_steps.is_empty(), "There must be at least one step.");
	ERR_FAIL_COND_MSG(!p_periods.is_empty() && p_periods.size() != p_steps.size(), "There must be a period for each step, or none at all.");
	for (int i = 0; i < p_steps.size(); i++) {
		ERR_FAIL_COND_MSG(!(p_steps[i] > 0.0) || !Math::is_finite(p_steps[i]), "The steps must be above 0.");
		ERR_FAIL_COND_MSG(!p_periods.is_empty() && !(p_periods[i] >= 0.0 && p_periods[i] / p_steps[i] < 1e15), "The periods can't be negative.");
	}
	steps.clear();
	periods.clear();
	for (int i = 0; i < p_steps.size(); i++) {
		steps.push_back(p_steps[i]);
		periods.push_back(p_periods.is_empty() ? 0 : (int64_t)Math::round(p_periods[i] / p_steps[i]));
	}
	sent.clear();
	sent.resize(MAX_TICKS);
	confirmed[0] = -1;
	confirmed[1] = -1;
	newest = -1;
}

// A packet has the tick, how many ticks ago the two states were that the guess is made from, how many objects there
// are, and then what the guesses got wrong.
static void write_number(LocalVector<uint8_t> &r_data, uint64_t p_value) {
	uint64_t value = p_value;
	while (value >= 128) {
		r_data.push_back((uint8_t)(value | 128));
		value >>= 7;
	}
	r_data.push_back((uint8_t)value);
}

static bool read_number(const PackedByteArray &p_data, int &r_place, uint64_t &r_value) {
	r_value = 0;
	for (int shift = 0; shift < 63; shift += 7) {
		if (r_place >= p_data.size()) {
			return false;
		}
		const uint8_t byte = p_data[r_place++];
		r_value |= (uint64_t)(byte & 127) << shift;
		if (byte < 128) {
			return true;
		}
	}
	return false;
}

PackedByteArray MathdotStateCoder::encode(int64_t p_tick, const PackedFloat64Array &p_values) {
	PackedByteArray packet;
	ERR_FAIL_COND_V_MSG(steps.is_empty(), packet, "Call setup() first.");
	ERR_FAIL_COND_V_MSG(p_tick <= newest, packet, "Every tick must be later than the one before.");
	ERR_FAIL_COND_V_MSG(p_values.size() % steps.size() != 0, packet, "Every object needs one value for each step.");
	State state;
	state.tick = p_tick;
	state.values.resize(p_values.size());
	for (int i = 0; i < p_values.size(); i++) {
		const int channel = i % steps.size();
		const double units = Math::round(p_values[i] / steps[channel]);
		ERR_FAIL_COND_V_MSG(!(Math::abs(units) < 1e15), packet, "A value is too large for its step, or not a number.");
		state.values[i] = periods[channel] ? Math::posmod((int64_t)units, periods[channel]) : (int64_t)units;
	}
	const State *last = p_tick - confirmed[0] < MAX_TICKS / 2 ? _find(confirmed[0]) : nullptr;
	const State *before = last && p_tick - confirmed[1] < MAX_TICKS / 2 ? _find(confirmed[1]) : nullptr;
	LocalVector<uint8_t> header;
	write_number(header, p_tick);
	header.push_back(last ? p_tick - last->tick : 0);
	header.push_back(before ? last->tick - before->tick : 0);
	write_number(header, p_values.size() / steps.size());
	BitCoder coder;
	Model model;
	model.kinds.resize(steps.size());
	for (uint32_t i = 0; i < state.values.size(); i++) {
		const int channel = i % steps.size();
		const int64_t miss = _wrap(state.values[i] - _guess(last, before, p_tick, i), channel);
		model.code(coder, miss, channel, _get_context(last, before, p_tick, i));
	}
	coder.finish();
	packet.resize(header.size() + coder.written.size());
	uint8_t *w = packet.ptrw();
	for (uint32_t i = 0; i < header.size(); i++) {
		w[i] = header[i];
	}
	for (uint32_t i = 0; i < coder.written.size(); i++) {
		w[header.size() + i] = coder.written[i];
	}
	newest = p_tick;
	sent[p_tick % MAX_TICKS] = state;
	return packet;
}

void MathdotStateCoder::confirm(int64_t p_tick) {
	if (p_tick <= confirmed[0] || !_find(p_tick)) {
		return;
	}
	confirmed[1] = confirmed[0];
	confirmed[0] = p_tick;
}

Dictionary MathdotStateCoder::decode(const PackedByteArray &p_packet) {
	Dictionary result;
	ERR_FAIL_COND_V_MSG(steps.is_empty(), result, "Call setup() first.");
	int place = 0;
	uint64_t tick = 0;
	uint64_t objects = 0;
	// Packets come from outside, so nothing in them can be trusted.
	if (!read_number(p_packet, place, tick) || place + 2 > p_packet.size()) {
		return result;
	}
	const int last_ago = p_packet[place++];
	const int before_ago = p_packet[place++];
	if (!read_number(p_packet, place, objects) || objects > (1 << 20) / steps.size()) {
		return result;
	}
	if (newest - (int64_t)tick >= MAX_TICKS / 2) {
		return result; // Too old to be of any use.
	}
	const State *last = nullptr;
	const State *before = nullptr;
	if (last_ago > 0) {
		last = _find((int64_t)tick - last_ago);
		if (!last) {
			return result;
		}
		if (before_ago > 0) {
			before = _find(last->tick - before_ago);
			if (!before) {
				return result;
			}
		}
	}
	State state;
	state.tick = tick;
	state.values.resize(objects * steps.size());
	BitCoder coder;
	coder.start_reading(p_packet.ptr() + place, p_packet.size() - place);
	Model model;
	model.kinds.resize(steps.size());
	for (uint32_t i = 0; i < state.values.size(); i++) {
		const int channel = i % steps.size();
		if (coder.place > coder.size + 8) {
			return result; // A damaged packet.
		}
		const uint64_t miss = model.code(coder, 0, channel, _get_context(last, before, tick, i));
		const int64_t value = (int64_t)((uint64_t)_guess(last, before, tick, i) + miss);
		if (Math::abs(value) > (int64_t)1 << 51) {
			return result;
		}
		state.values[i] = periods[channel] ? Math::posmod(value, periods[channel]) : value;
	}
	result["tick"] = (int64_t)tick;
	result["values"] = _to_values(state);
	newest = MAX(newest, (int64_t)tick);
	sent[tick % MAX_TICKS] = state;
	return result;
}

PackedFloat64Array MathdotStateCoder::get_state(int64_t p_tick) const {
	const State *state = _find(p_tick);
	return state ? _to_values(*state) : PackedFloat64Array();
}

void MathdotStateCoder::_bind_methods() {
	ClassDB::bind_method(D_METHOD("setup", "steps", "periods"), &MathdotStateCoder::setup, DEFVAL(PackedFloat64Array()));
	ClassDB::bind_method(D_METHOD("encode", "tick", "values"), &MathdotStateCoder::encode);
	ClassDB::bind_method(D_METHOD("confirm", "tick"), &MathdotStateCoder::confirm);
	ClassDB::bind_method(D_METHOD("decode", "packet"), &MathdotStateCoder::decode);
	ClassDB::bind_method(D_METHOD("get_state", "tick"), &MathdotStateCoder::get_state);
}

// MathdotRepair

// Bytes as a number system with 256 elements, in which every number but 0 can be divided by.
struct ByteField {
	uint8_t powers[512];
	uint8_t logs[256] = {};

	ByteField() {
		int value = 1;
		for (int i = 0; i < 255; i++) {
			powers[i] = value;
			powers[i + 255] = value;
			logs[value] = i;
			value <<= 1;
			if (value & 256) {
				value ^= 0x11d;
			}
		}
		powers[510] = 1;
		powers[511] = 2;
	}
	uint8_t multiply(uint8_t p_a, uint8_t p_b) const { return p_a && p_b ? powers[logs[p_a] + logs[p_b]] : 0; }
	uint8_t invert(uint8_t p_a) const { return powers[255 - logs[p_a]]; }
	// Adds p_factor times one row of bytes to another.
	void add(uint8_t *r_to, const uint8_t *p_from, uint8_t p_factor, int p_count) const {
		if (p_factor == 0) {
			return;
		}
		uint8_t table[256];
		for (int i = 0; i < 256; i++) {
			table[i] = multiply(i, p_factor);
		}
		for (int i = 0; i < p_count; i++) {
			r_to[i] ^= table[p_from[i]];
		}
	}
	// How much of each packet goes into each repair. With these numbers, any choice of rows can be solved.
	uint8_t get_factor(int p_repair, int p_packet) const { return invert((uint8_t)(255 - p_repair) ^ (uint8_t)p_packet); }
};

static const ByteField &get_field() {
	static const ByteField field;
	return field;
}

// The length comes first, so that packets of different lengths can be mixed.
static void put_padded(const PackedByteArray &p_packet, LocalVector<uint8_t> &r_row) {
	for (uint32_t i = 0; i < r_row.size(); i++) {
		const int64_t place = (int64_t)i - 4;
		r_row[i] = place < 0 ? (uint8_t)((uint32_t)p_packet.size() >> (8 * i)) : (place < p_packet.size() ? p_packet[place] : 0);
	}
}

TypedArray<PackedByteArray> MathdotRepair::make_repairs(const TypedArray<PackedByteArray> &p_packets, int p_count) {
	TypedArray<PackedByteArray> repairs;
	ERR_FAIL_COND_V(p_count < 0 || p_packets.is_empty(), repairs);
	ERR_FAIL_COND_V_MSG(p_packets.size() + p_count > 256, repairs, "There can be 256 packets and repairs in one group.");
	int length = 0;
	for (int i = 0; i < p_packets.size(); i++) {
		length = MAX(length, (int)PackedByteArray(p_packets[i]).size() + 4);
	}
	const ByteField &field = get_field();
	LocalVector<LocalVector<uint8_t>> rows;
	rows.resize(p_count);
	for (LocalVector<uint8_t> &row : rows) {
		row.resize_initialized(length);
	}
	LocalVector<uint8_t> padded;
	padded.resize(length);
	for (int i = 0; i < p_packets.size(); i++) {
		put_padded(p_packets[i], padded);
		for (int j = 0; j < p_count; j++) {
			field.add(rows[j].ptr(), padded.ptr(), field.get_factor(j, i), length);
		}
	}
	for (const LocalVector<uint8_t> &row : rows) {
		PackedByteArray repair;
		repair.resize(length);
		memcpy(repair.ptrw(), row.ptr(), length);
		repairs.push_back(repair);
	}
	return repairs;
}

TypedArray<PackedByteArray> MathdotRepair::restore(const Array &p_packets, const Array &p_repairs) {
	TypedArray<PackedByteArray> result;
	ERR_FAIL_COND_V_MSG(p_packets.size() + p_repairs.size() > 256, result, "There can be 256 packets and repairs in one group.");
	LocalVector<int> missing;
	for (int i = 0; i < p_packets.size(); i++) {
		if (p_packets[i].get_type() == Variant::NIL) {
			missing.push_back(i);
		} else {
			ERR_FAIL_COND_V_MSG(p_packets[i].get_type() != Variant::PACKED_BYTE_ARRAY, result, "The packets must be byte arrays, or null for those that are missing.");
		}
	}
	LocalVector<int> used;
	int length = 0;
	for (int i = 0; i < p_repairs.size() && used.size() < missing.size(); i++) {
		if (p_repairs[i].get_type() == Variant::NIL) {
			continue;
		}
		ERR_FAIL_COND_V_MSG(p_repairs[i].get_type() != Variant::PACKED_BYTE_ARRAY, result, "The repairs must be byte arrays, or null for those that are missing.");
		const int size = PackedByteArray(p_repairs[i]).size();
		if (size < 4 || (length != 0 && size != length)) {
			return result; // Not from the same group.
		}
		length = size;
		used.push_back(i);
	}
	if (used.size() < missing.size()) {
		return result;
	}
	const ByteField &field = get_field();
	const int count = missing.size();
	LocalVector<LocalVector<uint8_t>> rows;
	LocalVector<LocalVector<uint8_t>> factors;
	rows.resize(count);
	factors.resize(count);
	LocalVector<uint8_t> padded;
	padded.resize(length);
	for (int i = 0; i < count; i++) {
		const PackedByteArray repair = p_repairs[used[i]];
		rows[i].resize(length);
		memcpy(rows[i].ptr(), repair.ptr(), length);
		for (const int packet : missing) {
			factors[i].push_back(field.get_factor(used[i], packet));
		}
	}
	// Take out what is known, and solve for the rest.
	for (int i = 0; i < p_packets.size() && count > 0; i++) {
		if (p_packets[i].get_type() == Variant::NIL) {
			continue;
		}
		const PackedByteArray packet = p_packets[i];
		if (packet.size() + 4 > length) {
			return result;
		}
		put_padded(packet, padded);
		for (int j = 0; j < count; j++) {
			field.add(rows[j].ptr(), padded.ptr(), field.get_factor(used[j], i), length);
		}
	}
	for (int i = 0; i < count; i++) {
		int pivot = i;
		while (pivot < count && factors[pivot][i] == 0) {
			pivot++;
		}
		ERR_FAIL_COND_V(pivot == count, result);
		SWAP(rows[i], rows[pivot]);
		SWAP(factors[i], factors[pivot]);
		const uint8_t inverse = field.invert(factors[i][i]);
		for (uint8_t &byte : rows[i]) {
			byte = field.multiply(byte, inverse);
		}
		for (uint8_t &byte : factors[i]) {
			byte = field.multiply(byte, inverse);
		}
		for (int j = 0; j < count; j++) {
			if (j != i) {
				const uint8_t factor = factors[j][i];
				field.add(rows[j].ptr(), rows[i].ptr(), factor, length);
				field.add(factors[j].ptr(), factors[i].ptr(), factor, count);
			}
		}
	}
	TypedArray<PackedByteArray> restored;
	for (int i = 0, next = 0; i < p_packets.size(); i++) {
		if (p_packets[i].get_type() != Variant::NIL) {
			restored.push_back(p_packets[i]);
			continue;
		}
		const LocalVector<uint8_t> &row = rows[next++];
		const uint32_t size = row[0] | row[1] << 8 | row[2] << 16 | (uint32_t)row[3] << 24;
		if (size > (uint32_t)length - 4) {
			return result; // Something was damaged on the way.
		}
		PackedByteArray packet;
		packet.resize(size);
		if (size > 0) {
			memcpy(packet.ptrw(), row.ptr() + 4, size);
		}
		restored.push_back(packet);
	}
	return restored;
}

void MathdotRepair::_bind_methods() {
	ClassDB::bind_static_method("MathdotRepair", D_METHOD("make_repairs", "packets", "count"), &MathdotRepair::make_repairs);
	ClassDB::bind_static_method("MathdotRepair", D_METHOD("restore", "packets", "repairs"), &MathdotRepair::restore);
}

// MathdotStateDiff

static uint64_t mix(uint64_t p_value) {
	// SplitMix64.
	p_value += 0x9e3779b97f4a7c15ull;
	p_value = (p_value ^ (p_value >> 30)) * 0xbf58476d1ce4e5b9ull;
	p_value = (p_value ^ (p_value >> 27)) * 0x94d049bb133111ebull;
	return p_value ^ (p_value >> 31);
}

static constexpr int64_t MAX_DIFF_CELLS = 1 << 22;

// An item is part of cell i with a chance of 2 / (i + 2), and always part of the first one.
// So the chance that it skips all cells after i up to j is (i + 1)(i + 2) / ((j + 1)(j + 2)), which can be solved for j.
void MathdotStateDiff::Walker::advance() {
	random = mix(random);
	const double chance = (double)((random >> 11) + 1) / (double)(1ull << 53);
	const double i = cell;
	const double next = Math::ceil(Math::sqrt(0.25 + (i + 1.0) * (i + 2.0) / chance) - 1.5);
	cell = MAX(cell + 1, (int64_t)MIN(next, 1e15));
}

MathdotStateDiff::Walker MathdotStateDiff::_start(uint64_t p_item) const {
	Walker walker;
	walker.item = p_item;
	walker.random = mix(mix(p_item ^ (uint64_t)key) + (uint64_t)key);
	walker.check = walker.random >> 32;
	return walker;
}

void MathdotStateDiff::_collect(LocalVector<Walker> &r_walkers, int64_t p_cell, Cell &r_cell) {
	SortArray<Walker> sorter;
	while (!r_walkers.is_empty() && r_walkers[0].cell == p_cell) {
		Walker walker = r_walkers[0];
		r_cell.add(walker.item, walker.check, walker.count);
		walker.advance();
		sorter.adjust_heap(0, 0, r_walkers.size(), walker, r_walkers.ptr());
	}
}

bool MathdotStateDiff::_is_single(const Cell &p_cell) const {
	return (p_cell.count == 1 || p_cell.count == -1) && _start(p_cell.items).check == p_cell.checks;
}

void MathdotStateDiff::_make_cells(int64_t p_count) {
	while ((int64_t)own_cells.size() < p_count) {
		Cell cell;
		_collect(own, own_cells.size(), cell);
		own_cells.push_back(cell);
	}
}

int64_t MathdotStateDiff::make_item(int64_t p_id, const PackedByteArray &p_state) {
	ERR_FAIL_COND_V_MSG(p_id < 0 || p_id > UINT32_MAX, 0, "The id must be from 0 to 4294967295.");
	uint64_t hash = p_state.size();
	for (const uint8_t byte : p_state) {
		hash = (hash ^ byte) * 0x100000001b3ull;
	}
	return (int64_t)(((uint64_t)p_id << 32) | (mix(hash) >> 32));
}

void MathdotStateDiff::set_items(const PackedInt64Array &p_items, int64_t p_key) {
	key = p_key;
	own.clear();
	own_cells.clear();
	found.clear();
	differences.clear();
	missing.clear();
	extra.clear();
	HashSet<int64_t> known;
	for (const int64_t item : p_items) {
		if (known.has(item)) {
			own.clear();
			ERR_FAIL_MSG("Every item can only be in the list once.");
		}
		known.insert(item);
		own.push_back(_start(item)); // All start at the first cell, so this is a heap already.
	}
}

PackedByteArray MathdotStateDiff::get_cells(int64_t p_from, int64_t p_count) {
	PackedByteArray bytes;
	ERR_FAIL_COND_V(p_from < 0 || p_count < 0 || p_from > MAX_DIFF_CELLS || p_count > MAX_DIFF_CELLS - p_from, bytes);
	_make_cells(p_from + p_count);
	for (int64_t i = p_from; i < p_from + p_count; i++) {
		const Cell &cell = own_cells[i];
		for (int j = 0; j < 8; j++) {
			bytes.push_back(cell.items >> (8 * j));
		}
		for (int j = 0; j < 4; j++) {
			bytes.push_back(cell.checks >> (8 * j));
		}
		uint64_t count = cell.count;
		for (; count >= 128; count >>= 7) {
			bytes.push_back((count & 127) | 128);
		}
		bytes.push_back(count);
	}
	return bytes;
}

bool MathdotStateDiff::is_done() const {
	// Every item is part of the first cell, so once that is empty, nothing is left.
	return !differences.is_empty() && differences[0].count == 0 && differences[0].items == 0 && differences[0].checks == 0;
}

bool MathdotStateDiff::read_cells(const PackedByteArray &p_cells) {
	const uint8_t *r = p_cells.ptr();
	const int64_t size = p_cells.size();
	LocalVector<int64_t> open;
	SortArray<Walker> sorter;
	for (int64_t at = 0; at < size && !is_done();) {
		Cell cell;
		ERR_FAIL_COND_V_MSG(at + 13 > size || differences.size() >= MAX_DIFF_CELLS, false, "These are not valid cells.");
		for (int j = 0; j < 8; j++) {
			cell.items |= (uint64_t)r[at++] << (8 * j);
		}
		for (int j = 0; j < 4; j++) {
			cell.checks |= (uint32_t)r[at++] << (8 * j);
		}
		for (int shift = 0;; shift += 7) {
			ERR_FAIL_COND_V_MSG(at >= size || shift > 35, false, "These are not valid cells.");
			const uint8_t byte = r[at++];
			cell.count |= (int64_t)(byte & 127) << shift;
			if (byte < 128) {
				break;
			}
		}
		const int64_t index = differences.size();
		_make_cells(index + 1);
		cell.add(own_cells[index].items, own_cells[index].checks, -own_cells[index].count);
		_collect(found, index, cell);
		differences.push_back(cell);

		// A cell with a single item left tells which one it is. Taking that out of its other cells can leave more of them with a single one.
		open.push_back(index);
		while (!open.is_empty()) {
			const Cell single = differences[open[open.size() - 1]];
			open.resize(open.size() - 1);
			if (!_is_single(single)) {
				continue;
			}
			ERR_FAIL_COND_V_MSG(missing.size() + extra.size() > (int64_t)differences.size(), false, "These cells don't make sense. Both sides need the same key.");
			(single.count > 0 ? missing : extra).push_back(single.items);
			Walker walker = _start(single.items);
			walker.count = -single.count;
			while (walker.cell < (int64_t)differences.size()) {
				differences[walker.cell].add(walker.item, walker.check, walker.count);
				if (_is_single(differences[walker.cell])) {
					open.push_back(walker.cell);
				}
				walker.advance();
			}
			found.push_back(walker);
			sorter.push_heap(0, found.size() - 1, 0, walker, found.ptr());
		}
	}
	return is_done();
}

void MathdotStateDiff::_bind_methods() {
	ClassDB::bind_static_method("MathdotStateDiff", D_METHOD("make_item", "id", "state"), &MathdotStateDiff::make_item);
	ClassDB::bind_static_method("MathdotStateDiff", D_METHOD("get_item_id", "item"), &MathdotStateDiff::get_item_id);
	ClassDB::bind_method(D_METHOD("set_items", "items", "key"), &MathdotStateDiff::set_items, DEFVAL(0));
	ClassDB::bind_method(D_METHOD("get_cells", "from", "count"), &MathdotStateDiff::get_cells);
	ClassDB::bind_method(D_METHOD("read_cells", "cells"), &MathdotStateDiff::read_cells);
	ClassDB::bind_method(D_METHOD("get_read_count"), &MathdotStateDiff::get_read_count);
	ClassDB::bind_method(D_METHOD("is_done"), &MathdotStateDiff::is_done);
	ClassDB::bind_method(D_METHOD("get_missing"), &MathdotStateDiff::get_missing);
	ClassDB::bind_method(D_METHOD("get_extra"), &MathdotStateDiff::get_extra);
}
