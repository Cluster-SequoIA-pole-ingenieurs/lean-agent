import { appendFile, mkdir } from "node:fs/promises";
import path from "node:path";

export type ExperimentEvent = {
  event: "lean_check";
  check_id: string;
  timestamp: string;

  file: string;
  runner: "direct" | "kern";
  timeout_ms: number;

  status:
    | "success"
    | "error"
    | "timeout"
    | "cancelled"
    | "infrastructure_error";

  exit_code: number | null;
  duration_ms: number;

  stdout?: string;
  stderr?: string;
};

export async function logExperimentEvent(
  projectRoot: string,
  event: ExperimentEvent,
): Promise<void> {
  const logDir = path.join(projectRoot, "experiments");
  const logFile = path.join(logDir, "events.jsonl");

  await mkdir(logDir, { recursive: true });

  await appendFile(
    logFile,
    `${JSON.stringify(event)}\n`,
    "utf8",
  );
}