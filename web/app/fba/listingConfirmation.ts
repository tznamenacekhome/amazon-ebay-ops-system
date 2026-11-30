export type ConfirmationAllocation = {
    id: string;
    source_key: string;
    quantity: number;
    listed_quantity: number;
    transferred_quantity?: number;
    suggested_sku?: string | null;
    snapshot: { amazon_title?: string | null; title?: string | null };
};

export function allocationTitle(allocation: ConfirmationAllocation) {
    return allocation.snapshot.amazon_title?.trim() || allocation.snapshot.title?.trim() || "Title unavailable";
}

export function confirmationSelection(allocations: ConfirmationAllocation[], quantities: Record<string, string>) {
    return Object.fromEntries(allocations.map(allocation => {
        const remaining = Math.max(0, allocation.quantity - allocation.listed_quantity - (allocation.transferred_quantity || 0));
        const requested = Number(quantities[allocation.source_key] ?? remaining);
        // Only exported, still-pending units can be confirmed. Explicit zeroes
        // preserve the operator's post-export deselection in the Prep Queue.
        const quantity = Number.isInteger(requested) && requested > 0 ? Math.min(requested, remaining) : 0;
        return [allocation.id, { quantity: String(quantity), sku: allocation.suggested_sku || "" }];
    }));
}
