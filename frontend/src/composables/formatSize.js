const KB = 1024

export function formatSize(bytes) {
  if (bytes < KB) return `${bytes}B`
  const [value, unit] = bytes < KB * KB ? [bytes / KB, 'KB'] : [bytes / KB / KB, 'MB']
  return `${Math.ceil(value * 10) / 10}${unit}`
}
