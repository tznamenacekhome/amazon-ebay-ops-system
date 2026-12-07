// Each cache has its own entry and size budget. Reading an entry keeps it hot.
export class SourcingCacheEntries<T> {
  private entries = new Map<string, { value: T; size: number }>();
  private size = 0;

  constructor(private maxEntries: number, private maxSize: number) {}

  get(key: string) {
    const entry = this.entries.get(key);
    if (!entry) return undefined;
    this.entries.delete(key);
    this.entries.set(key, entry);
    return entry.value;
  }

  set(key: string, value: T, size: number) {
    this.remove(key);
    if (size > Math.min(this.maxSize, 4 * 1024 * 1024)) return;
    while (this.entries.size >= this.maxEntries || this.size + size > this.maxSize) {
      this.remove(this.entries.keys().next().value!);
    }
    this.entries.set(key, { value, size });
    this.size += size;
  }

  clear() {
    this.entries.clear();
    this.size = 0;
  }

  private remove(key: string) {
    const entry = this.entries.get(key);
    if (entry) {
      this.size -= entry.size;
      this.entries.delete(key);
    }
  }
}
