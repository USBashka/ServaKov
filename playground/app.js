// The library `playground`, written by `kova build`. Its types are in app.d.ts.
//
//     import { instantiate } from "./app.js";
//     const library = await instantiate();

// Each call gives a program of its own, with its own memory.
export async function instantiate() {
    const $ = await $instance.start();
    return {
        render(source) {
            $check_type(source, "source", "string");
            return $.run(() => $.read_text($.wasm.kovaCall_render($.text(source))));
        },
        render_localized(source, locale) {
            $check_type(source, "source", "string");
            $check_type(locale, "locale", "string");
            return $.run(() => $.read_text($.wasm.kovaCall_render_localized($.text(source), $.text(locale))));
        },
    };
}

// The runtime for the calls above.
//
// Text and arrays are copied, each way, in a block of the module's memory: the number of bytes or items, which has
// 32 bits, and those from byte 8 on. Null is address 0. Addresses are unsigned (`>>> 0`), and a view of the memory is
// made anew each time, as a call may grow the memory, which empties older views.

const $file = new URL("./app.wasm", import.meta.url);
const $encoder = new TextEncoder();
// A `U+FEFF` at the start is text too.
const $decoder = new TextDecoder("utf-8", { ignoreBOM: true });

// What the browser itself knows of an array of numbers, whatever its class or its properties say.
const $arrays = Object.getPrototypeOf(Uint8Array.prototype);
const $known = (name) => {
    const { get } = Object.getOwnPropertyDescriptor($arrays, name);
    return (array) => get.call(array);
};
const $type_of = $known(Symbol.toStringTag);
const $length_of = $known("length");

// The length of each text, a number of four bytes, then all of them.
function $packed(texts) {
    const parts = texts.map((text) => $encoder.encode(text));
    const lengths = Uint32Array.from(parts, (part) => part.length);
    const all = new Uint8Array(parts.reduce((sum, part) => sum + part.length, lengths.byteLength));
    all.set(new Uint8Array(lengths.buffer));
    let at = lengths.byteLength;
    for (const part of parts) {
        all.set(part, at);
        at += part.length;
    }
    return all;
}

let $module;

// The compiled module, for all that this page instantiates.
function $compile() {
    // One that failed, as without a network, is tried again by the next call.
    return $module ??= $load().catch((error) => {
        $module = undefined;
        throw error;
    });
}


async function $load() {
    let bytes;
    // Node's `fetch` reads no files.
    const files = $file.protocol === "file:" && globalThis.process?.getBuiltinModule?.("node:fs/promises");
    if (files) {
        bytes = await files.readFile($file);
    } else {
        const response = await fetch($file);
        if (!response.ok) throw new Error(`${$file} can't be loaded: status ${response.status}`);
        // Compiles as it loads, if the server says what it is.
        if (response.headers.get("Content-Type") === "application/wasm") return WebAssembly.compileStreaming(response);
        bytes = await response.arrayBuffer();
    }
    return WebAssembly.compile(bytes);
}

// One program: a module's memory and functions.
class $instance {
    wasm;
    // Whether a call into it threw. It left its work half done, so there is no other.
    ended = false;
    // Whether one runs now.
    running = false;
    // What it said of its panic.
    said = "";
    // By stream, the start of a line.
    lines = ["", "", ""];

    static async start() {
        const $ = new $instance();
        const decoders = [1, 2, 3].map(() => new TextDecoder());
        const { exports } = await WebAssembly.instantiate(await $compile(), { kova: {
            write(stream, at, count) {
                $.write(stream, decoders[stream - 1].decode($.view(Uint8Array, at, count), { stream: true }));
            },
            random(at, count) {
                crypto.getRandomValues($.view(Uint8Array, at, count));
            },
            monotonic: () => performance.now(),
            wall: () => Date.now(),
            // What a program's tasks wait by, which a module asks for if it has a lock or a stop. Nothing waits in a
            // library: a call that would have to is a panic before it gets here.
            suspend() {},
            turn() {},
            timer() {},
        } });
        $.wasm = exports;
        $.run(() => {
            exports.main(0, 0);
        });
        return $;
    }


    view(Type, at, count) {
        return new Type(this.wasm.memory.buffer, at >>> 0, count >>> 0);
    }

    // `stream` is 1 for output, 2 for errors, 3 for a panic, which is shown whole, with its trace.
    write(stream, text) {
        if (stream === 3) {
            this.said += text;
            return;
        }
        const lines = (this.lines[stream] + text).split("\n");
        this.lines[stream] = lines.pop();
        for (const line of lines) (stream === 1 ? console.log : console.error)(line);
    }


    // The error for the page, once a call into the module threw `error`: a panic, or a stack that overflowed.
    failed(error) {
        const said = this.said.trimEnd() || `panic: ${error}`;
        console.error(said);
        const panic = new Error(said.replace("panic: ", ""), { cause: error });
        panic.name = "Panic";
        return panic;
    }

    // Calls the module. Whatever it throws ends it.
    run(call) {
        if (this.ended) throw new Error("this library has panicked, and can't go on: `instantiate()` gives a new one");
        // What it holds just now may not change: only a function of the page's that stands in for one of the browser's,
        // as its own `console.log`, gets here.
        if (this.running) throw new Error("this library can't be called while it runs, as from a changed `console.log`");
        this.running = true;
        try {
            return call();
        } catch (error) {
            this.ended = true;
            throw this.failed(error);
        } finally {
            this.running = false;
        }
    }

    // The address of a new block, which the function that is called frees.
    block(Type, items, count) {
        const length = $length_of(items);
        const at = this.wasm.kovaRoom(count, length * Type.BYTES_PER_ELEMENT);
        this.view(Type, at + 8, length).set(items);
        return at;
    }

    array(Type, items) {
        return items == null ? 0 : this.block(Type, items, $length_of(items));
    }

    // Up to three UTF-8 bytes per UTF-16 code unit, even for a lone surrogate.
    short = new Uint8Array(3 * 64);

    text(text) {
        if (text == null) return 0;
        if (3 * text.length > this.short.length) return this.array(Uint8Array, $encoder.encode(text));

        // A new array costs more than a short copy. Let the browser handle all but ASCII.
        const bytes = this.short;
        let count = text.length;
        for (let i = 0; i < count; i++) {
            const c = text.charCodeAt(i);
            if (c > 127) {
                count = $encoder.encodeInto(text, bytes).written;
                break;
            }
            bytes[i] = c;
        }
        const at = this.wasm.kovaRoom(count, count);
        const to = this.view(Uint8Array, at + 8, count);
        for (let i = 0; i < count; i++) to[i] = bytes[i];
        return at;
    }

    // Copies what the block at `at` holds, and frees it.
    read_array(Type, at) {
        if (at === 0) return null;
        const items = this.view(Type, at + 8, this.view(Uint32Array, at, 1)[0]).slice();
        this.wasm.kovaFree(at);
        return items;
    }

    read_text(at) {
        if (at === 0) return null;
        const text = $decoder.decode(this.view(Uint8Array, at + 8, this.view(Uint32Array, at, 1)[0]));
        this.wasm.kovaFree(at);
        return text;
    }

}

// Checks of arguments, all before the first is used.

function $refuse(value, name, wanted) {
    let shown = typeof value;
    if (value == null || shown === "number" || shown === "boolean") shown = `${value}`;
    else if (shown === "bigint") shown = `${value}n`;
    else if (shown === "object") shown = `an object of the class ${value.constructor?.name}`;
    else shown = `a ${shown}`;
    if (shown === wanted) {
        shown = "a proxy of such an object, as a framework makes for its state, or from another copy of app.js";
        wanted = `the object itself (${wanted})`;
    }
    throw new TypeError(`\`${name}\` is ${shown}, and has to be ${wanted}`);
}

function $check_integer(value, name, least, most) {
    if (!Number.isInteger(value) || value < least || value > most) {
        $refuse(value, name, `a whole number from ${least} to ${most}`);
    }
}

function $check_bigint(value, name, least, most) {
    if (typeof value !== "bigint" || value < least || value > most) {
        $refuse(value, name, `a bigint from ${least}n to ${most}n`);
    }
}

function $check_type(value, name, type) {
    if (typeof value !== type) $refuse(value, name, `a ${type}`);
}

function $check_array(value, name, Type) {
    if (!ArrayBuffer.isView(value) || $type_of(value) !== Type.name) $refuse(value, name, `a ${Type.name}`);
    try {
        $arrays.keys.call(value);
    } catch {
        throw new TypeError(`\`${name}\` is a ${Type.name} whose memory was given away, as to a worker, or shrunk`);
    }
}
