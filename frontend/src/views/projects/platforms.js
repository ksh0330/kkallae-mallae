export const PLATFORMS = [
  { value: 'windows', label: 'Windows' },
  { value: 'macos', label: 'macOS' },
  { value: 'linux', label: 'Linux' },
]

export function platformLabels(values) {
  return PLATFORMS.filter(({ value }) => values.includes(value)).map(({ label }) => label).join(', ')
}
