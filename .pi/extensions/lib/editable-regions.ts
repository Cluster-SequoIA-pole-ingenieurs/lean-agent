import { readFile, writeFile } from "node:fs/promises";

const START = "-- EVOLVE-BLOCK-START";
const END = "-- EVOLVE-BLOCK-END";

export type EditableRegion = {
  start: number;
  end: number;
  startLine: number;
  endLine: number;
};

function escapeRegExp(value: string): string {
  return value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

function getLineOffsets(lines: string[]): number[] {
  const offsets: number[] = [];
  let offset = 0;

  for (const line of lines) {
    offsets.push(offset);
    offset += line.length + 1;
  }

  return offsets;
}

/**
 * Parse exactly two editable regions.
 *
 * Any malformed or incomplete marker structure is rejected.
 * Offsets are zero-based character offsets into the original text.
 */
export function getEditableRegions(
  text: string,
): EditableRegion[] | null {
  const lines = text.split("\n");
  const offsets = getLineOffsets(lines);

  const markerOccurrences =
    text.match(/EVOLVE-BLOCK-(?:START|END)/g) ?? [];

  if (markerOccurrences.length === 0) {
    return null;
  }

  // This POC requires exactly two complete editable regions.
  if (markerOccurrences.length !== 4) {
    return null;
  }

  const markers: Array<{
    kind: "start" | "end";
    line: number;
  }> = [];

  for (let i = 0; i < lines.length; i++) {
    const trimmed = lines[i].trim();

    if (trimmed === START) {
      markers.push({ kind: "start", line: i });
    } else if (trimmed === END) {
      markers.push({ kind: "end", line: i });
    }
  }

  if (markers.length !== 4) {
    return null;
  }

  if (
    markers[0].kind !== "start" ||
    markers[1].kind !== "end" ||
    markers[2].kind !== "start" ||
    markers[3].kind !== "end"
  ) {
    return null;
  }

  const regions: EditableRegion[] = [];

  for (let i = 0; i < markers.length; i += 2) {
    const startLine = markers[i].line;
    const endLine = markers[i + 1].line;

    if (endLine <= startLine) {
      return null;
    }

    regions.push({
      start: offsets[startLine] + lines[startLine].length + 1,
      end: offsets[endLine],
      startLine,
      endLine,
    });
  }

  return regions;
}

function findTargetTheorem(
  lines: string[],
  theoremName: string,
): {
  theoremLine: number;
  byLine: number;
} {
  // Deliberately constrained identifier syntax for this POC.
  if (!/^[A-Za-z_][A-Za-z0-9_'.]*$/.test(theoremName)) {
    throw new Error(
      `Unsupported theorem name "${theoremName}". ` +
        "Expected a simple Lean identifier, optionally qualified with dots.",
    );
  }

  const declarationRegex = new RegExp(
    `^\\s*(?:theorem|lemma)\\s+${escapeRegExp(theoremName)}(?=\\s|$)`,
  );

  const matches: number[] = [];

  for (let i = 0; i < lines.length; i++) {
    if (declarationRegex.test(lines[i])) {
      matches.push(i);
    }
  }

  if (matches.length !== 1) {
    throw new Error(
      `Expected exactly one theorem or lemma named "${theoremName}", ` +
        `but found ${matches.length}.`,
    );
  }

  const theoremLine = matches[0];

  // The declaration header may span multiple lines, but its final
  // line must end in ":= by" (optionally followed by a comment).
  const byRegex = /:=\s*by\s*(?:--.*)?$/;

  for (let i = theoremLine; i < lines.length; i++) {
    if (
      i > theoremLine &&
      lines[i].trim() !== "" &&
      !/^\s/.test(lines[i])
    ) {
      break;
    }

    if (byRegex.test(lines[i])) {
      return { theoremLine, byLine: i };
    }
  }

  throw new Error(
    `Could not identify a supported proof body for "${theoremName}". ` +
      "The declaration must end its header with ':= by' on a line of its own.",
  );
}

function findProofEnd(
  lines: string[],
  byLine: number,
): number {
  for (let i = byLine + 1; i < lines.length; i++) {
    const line = lines[i];

    if (line.trim() === "") {
      continue;
    }

    // In this POC, the first nonblank, unindented line after the
    // proof starts the next top-level declaration or closes a namespace.
    if (!/^\s/.test(line)) {
      return i;
    }
  }

  return lines.length;
}

/**
 * Ensure the file has the two expected editable regions.
 *
 * Existing valid markers are preserved. Malformed markers cause failure.
 * This function intentionally supports only a constrained Lean syntax subset.
 */
export async function prepareTheoremFile(
  filePath: string,
  theoremName: string,
): Promise<{ modified: boolean }> {
  const original = await readFile(filePath, "utf8");
  const lines = original.split("\n");

  const { theoremLine, byLine } = findTargetTheorem(
    lines,
    theoremName,
  );

  const existingRegions = getEditableRegions(original);

  const containsMarkers =
    original.includes("EVOLVE-BLOCK-START") ||
    original.includes("EVOLVE-BLOCK-END");

  if (containsMarkers) {
    if (!existingRegions || existingRegions.length !== 2) {
      throw new Error(
        "The file contains missing, malformed, or unexpected editable-region markers.",
      );
    }

    const theoremOffset = getLineOffsets(lines)[theoremLine];
    const offsets = getLineOffsets(lines);

    // Auxiliary region must finish before the target declaration.
    if (existingRegions[0].end > theoremOffset) {
      throw new Error(
        "The auxiliary editable region must be entirely before the target theorem.",
      );
    }

    // Proof region must start after the theorem's ':= by' line.
    if (
      existingRegions[1].start <=
      offsets[byLine] + lines[byLine].length
    ) {
      throw new Error(
        "The proof editable region must start after the theorem's ':= by' line.",
      );
    }

    // Ensure the proof region ends before the next top-level declaration.
    if (existingRegions[1].endLine > findProofEnd(lines, byLine)) {
      throw new Error(
        "The proof editable region extends beyond the supported proof body.",
      );
    }

    return { modified: false };
  }

  const proofEnd = findProofEnd(lines, byLine);

  const proofLines = lines
    .slice(byLine + 1, proofEnd)
    .filter((line) => line.trim() !== "");

  if (proofLines.length === 0) {
    throw new Error(
      `The proof of "${theoremName}" has no supported body to mark.`,
    );
  }

  // Insert the closing proof marker, then the opening proof marker.
  lines.splice(proofEnd, 0, `  ${END}`);
  lines.splice(byLine + 1, 0, `  ${START}`);

  // Insert the auxiliary region immediately before the theorem.
  lines.splice(
    theoremLine,
    0,
    START,
    "-- Auxiliary definitions and lemmas may be added here.",
    END,
    "",
  );

  const prepared = lines.join("\n");

  if (!getEditableRegions(prepared)) {
    throw new Error(
      "Internal error: generated editable-region markers failed validation.",
    );
  }

  await writeFile(filePath, prepared, "utf8");

  return { modified: true };
}