import messages from "@messages/en.json";

const catalogue: Record<string, string> = messages;

export const t = (key: string, params?: Record<string, string | number>): string => {
  const template = catalogue[key];
  if (template === undefined) return key;
  if (!params) return template;
  return template.replace(/\{(\w+)\}/g, (match, name: string) => (name in params ? String(params[name]) : match));
};
