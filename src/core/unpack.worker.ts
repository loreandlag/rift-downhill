/** Unzips and unpacks the data files beside the game, so that no picture waits for it. */
import { unpack } from './unpack.ts';
onmessage = async (e: MessageEvent<{ id: number; b: ArrayBuffer }>) => { const { id, b } = e.data; try { const o = unpack(await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()); (postMessage as any)({ id, o }, [o]); } catch (x) { postMessage({ id, bad: String(x) }); } };
