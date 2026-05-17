export function newId(): string {
  // Stable, dependency-free id.
  return `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`;
}

export function generateUserId(): string {
  const n = Math.floor(Math.random() * 9000 + 1000);
  return `user_${n}`;
}
