export type SseEventHandler = (event: string, data: unknown) => void;

interface ParsedFrame {
  event: string;
  data: string;
}

function parseFrame(frame: string): ParsedFrame | null {
  let event = "message";
  const dataLines: string[] = [];

  for (const line of frame.split("\n")) {
    if (line.startsWith("event:")) {
      event = line.slice(6).trim();
    } else if (line.startsWith("data:")) {
      dataLines.push(line.slice(5).replace(/^ /, ""));
    }
  }

  if (dataLines.length === 0) {
    return null;
  }

  return { event, data: dataLines.join("\n") };
}

export async function readSse(
  response: Response,
  handler: SseEventHandler
): Promise<void> {
  const reader = response.body?.getReader();

  if (!reader) {
    throw new Error("Streaming is not supported by this browser.");
  }

  const decoder = new TextDecoder();
  let buffer = "";

  const flush = (frame: string) => {
    const parsed = parseFrame(frame);

    if (!parsed) {
      return;
    }

    let payload: unknown = parsed.data;

    try {
      payload = JSON.parse(parsed.data);
    } catch {
      // Leave non-JSON payloads as plain text.
    }

    handler(parsed.event, payload);
  };

  while (true) {
    const { done, value } = await reader.read();

    if (done) {
      break;
    }

    buffer += decoder.decode(value, { stream: true }).replace(/\r\n/g, "\n");

    let boundary = buffer.indexOf("\n\n");

    while (boundary !== -1) {
      const frame = buffer.slice(0, boundary);
      buffer = buffer.slice(boundary + 2);

      if (frame.trim()) {
        flush(frame);
      }

      boundary = buffer.indexOf("\n\n");
    }
  }

  buffer += decoder.decode();

  if (buffer.trim()) {
    flush(buffer);
  }
}
