import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { readFile } from "node:fs/promises";
import path from "node:path";

import { getEditableRegions } from "./lib/editable-regions.ts";

type EditOperation = {
  oldText: string;
  newText: string;
};

type EditInput = {
  path: string;
  edits: EditOperation[];
};

function isInsideDirectory(
  parent: string,
  target: string,
): boolean {
  const relative = path.relative(parent, target);

  return (
    relative !== "" &&
    relative !== ".." &&
    !relative.startsWith(`..${path.sep}`) &&
    !path.isAbsolute(relative)
  );
}

function reject(reason: string) {
  return {
    block: true as const,
    reason,
  };
}

function countOccurrences(
  text: string,
  needle: string,
): number {
  if (needle.length === 0) {
    return 0;
  }

  let count = 0;
  let offset = 0;

  while (true) {
    const index = text.indexOf(needle, offset);

    if (index === -1) {
      return count;
    }

    count++;
    offset = index + needle.length;
  }
}

export default function (pi: ExtensionAPI) {
  pi.on("tool_call", async (event) => {
    if (event.toolName !== "edit") {
      return;
    }

    const input = event.input as unknown as Partial<EditInput>;

    if (
      typeof input.path !== "string" ||
      !Array.isArray(input.edits)
    ) {
      // Let Pi's own schema validation handle malformed arguments.
      return;
    }

    const projectRoot = process.cwd();
    const leanRoot = path.resolve(projectRoot, "lean");
    const targetPath = path.resolve(projectRoot, input.path);

    // This guard is concerned with Lean files in the experiment's
    // working directory. Non-Lean files are left to the normal edit tool.
    if (
      !targetPath.endsWith(".lean") ||
      !isInsideDirectory(leanRoot, targetPath)
    ) {
      return;
    }

    let currentText: string;

    try {
      currentText = await readFile(targetPath, "utf8");
    } catch {
      return reject(
        "Edit rejected because the Lean file could not be validated. " +
          "Call experiment_start for the target theorem before editing.",
      );
    }

    let regions = getEditableRegions(currentText);

    if (!regions) {
      return reject(
        "Edit rejected: the Lean file does not contain valid editable-region markers. " +
          "Call experiment_start for this theorem before editing. " +
          "Do not insert or modify the markers manually.",
      );
    }

    for (const operation of input.edits) {
      if (
        typeof operation?.oldText !== "string" ||
        typeof operation?.newText !== "string" ||
        operation.oldText.length === 0
      ) {
        return reject(
          "Edit rejected: each edit must contain non-empty oldText " +
            "and a string newText.",
        );
      }

      if (
        operation.newText.includes("EVOLVE-BLOCK-START") ||
        operation.newText.includes("EVOLVE-BLOCK-END")
      ) {
        return reject(
          "Edit rejected: editable-region markers cannot be inserted or modified manually.",
        );
      }

      const occurrences = countOccurrences(
        currentText,
        operation.oldText,
      );

      if (occurrences !== 1) {
        return reject(
          `Edit rejected: oldText must match exactly once, but matched ${occurrences} times. ` +
            "Use a more specific edit.",
        );
      }

      const start = currentText.indexOf(operation.oldText);
      const end = start + operation.oldText.length;

      const containedInOneRegion = regions.some(
        (region) =>
          start >= region.start &&
          end <= region.end,
      );

      if (!containedInOneRegion) {
        return reject(
          "Edit rejected: the requested edit is outside the permitted editable regions " +
            "or crosses a marker boundary. Only auxiliary declarations and the proof body " +
            "may be edited.",
        );
      }

      // Simulate the edit before allowing the built-in tool to execute.
      currentText =
        currentText.slice(0, start) +
        operation.newText +
        currentText.slice(end);

      regions = getEditableRegions(currentText);

      if (!regions) {
        return reject(
          "Edit rejected: the resulting file would have malformed editable-region markers. " +
            "Call experiment_start if the file needs to be prepared again.",
        );
      }
    }
  });
}