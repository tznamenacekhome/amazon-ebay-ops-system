export const observedConditions = ["new", "open_box", "used_mint", "used_verygood", "used_good", "used_acceptable", "refurbished", "for_parts"] as const;
export function receivingConditionPatch(condition: unknown, quantity: number, raw: unknown) {
  if (condition === undefined || condition === null || condition === "") return {};
  if (!Number.isInteger(quantity) || quantity <= 0 || !observedConditions.includes(condition as typeof observedConditions[number])) {
    throw new Error("Choose a supported physically observed condition for received units.");
  }
  return { condition: String(condition), raw_import_json: {
    ...(raw && typeof raw === "object" && !Array.isArray(raw) ? raw : {}),
    mbop_receiving_condition: { condition, source: "operator_receiving", observed_at: new Date().toISOString() },
  } };
}
