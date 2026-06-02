#!/usr/bin/env node

const readline = require("node:readline");

const API_URL = "https://api.deepseek.com/chat/completions";
const DEFAULT_MODEL = process.env.DEEPSEEK_MODEL || "deepseek-v4-pro";

const toolSchema = {
  name: "ask_deepseek",
  description:
    "Ask DeepSeek a question and return its response. Use this for a second-model opinion, coding help, translation, summarization, or analysis.",
  inputSchema: {
    type: "object",
    additionalProperties: false,
    properties: {
      prompt: {
        type: "string",
        description: "The question or task to send to DeepSeek.",
      },
      system: {
        type: "string",
        description: "Optional system instructions for DeepSeek.",
      },
      model: {
        type: "string",
        description:
          "Optional DeepSeek model override. Defaults to DEEPSEEK_MODEL or deepseek-v4-pro.",
      },
      temperature: {
        type: "number",
        minimum: 0,
        maximum: 2,
        description: "Optional sampling temperature. Defaults to 0.2.",
      },
      max_tokens: {
        type: "integer",
        minimum: 1,
        maximum: 8192,
        description: "Optional response token limit. Defaults to 2048.",
      },
    },
    required: ["prompt"],
  },
};

function writeMessage(message) {
  process.stdout.write(`${JSON.stringify(message)}\n`);
}

function result(id, value) {
  writeMessage({ jsonrpc: "2.0", id, result: value });
}

function error(id, code, message, data) {
  writeMessage({ jsonrpc: "2.0", id, error: { code, message, data } });
}

async function callDeepSeek(args) {
  const apiKey = process.env.DEEPSEEK_API_KEY;
  if (!apiKey || apiKey.includes("PASTE_YOUR")) {
    throw new Error(
      "DEEPSEEK_API_KEY is not configured. Add your DeepSeek API key in Claude Desktop's MCP server env config."
    );
  }

  const messages = [];
  if (args.system) {
    messages.push({ role: "system", content: args.system });
  }
  messages.push({ role: "user", content: args.prompt });

  const response = await fetch(API_URL, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${apiKey}`,
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      model: args.model || DEFAULT_MODEL,
      messages,
      temperature: args.temperature ?? 0.2,
      max_tokens: args.max_tokens ?? 2048,
      stream: false,
    }),
  });

  const raw = await response.text();
  let payload;
  try {
    payload = JSON.parse(raw);
  } catch {
    payload = raw;
  }

  if (!response.ok) {
    const detail =
      typeof payload === "object" && payload?.error?.message
        ? payload.error.message
        : raw;
    throw new Error(`DeepSeek API error ${response.status}: ${detail}`);
  }

  const content = payload?.choices?.[0]?.message?.content;
  if (!content) {
    throw new Error(`DeepSeek returned an unexpected response: ${raw}`);
  }

  return content;
}

async function handleRequest(message) {
  const { id, method, params } = message;

  if (method === "initialize") {
    result(id, {
      protocolVersion: params?.protocolVersion || "2024-11-05",
      capabilities: {
        tools: {},
      },
      serverInfo: {
        name: "deepseek-mcp",
        version: "0.1.0",
      },
    });
    return;
  }

  if (method === "notifications/initialized") {
    return;
  }

  if (method === "ping") {
    result(id, {});
    return;
  }

  if (method === "tools/list") {
    result(id, { tools: [toolSchema] });
    return;
  }

  if (method === "tools/call") {
    if (params?.name !== "ask_deepseek") {
      error(id, -32602, `Unknown tool: ${params?.name || "(missing)"}`);
      return;
    }

    try {
      const text = await callDeepSeek(params.arguments || {});
      result(id, {
        content: [{ type: "text", text }],
      });
    } catch (err) {
      result(id, {
        isError: true,
        content: [{ type: "text", text: err.message }],
      });
    }
    return;
  }

  if (method === "resources/list") {
    result(id, { resources: [] });
    return;
  }

  if (method === "prompts/list") {
    result(id, { prompts: [] });
    return;
  }

  error(id, -32601, `Method not found: ${method}`);
}

const rl = readline.createInterface({
  input: process.stdin,
  crlfDelay: Number.POSITIVE_INFINITY,
});

rl.on("line", (line) => {
  if (!line.trim()) return;

  let message;
  try {
    message = JSON.parse(line);
  } catch (err) {
    error(null, -32700, `Invalid JSON: ${err.message}`);
    return;
  }

  handleRequest(message).catch((err) => {
    error(message.id ?? null, -32603, err.message);
  });
});
