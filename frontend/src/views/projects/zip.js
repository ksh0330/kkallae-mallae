// 압축하지 않는 zip(store)을 만든다. 작은 글 파일 몇 개를 한 번에 받게 하는 데만 쓴다.
const CRC = Array.from({ length: 256 }, (_, index) => {
  let value = index
  for (let bit = 0; bit < 8; bit += 1) value = value & 1 ? 0xedb88320 ^ (value >>> 1) : value >>> 1
  return value >>> 0
})

const crc32 = (bytes) => (bytes.reduce((crc, byte) => CRC[(crc ^ byte) & 0xff] ^ (crc >>> 8), 0xffffffff) ^ 0xffffffff) >>> 0

// [크기(2 또는 4바이트), 값] 목록을 리틀 엔디언 바이트로 바꾼다.
function record(fields) {
  const bytes = new Uint8Array(fields.reduce((total, [size]) => total + size, 0))
  const view = new DataView(bytes.buffer)
  let offset = 0
  for (const [size, value] of fields) {
    if (size === 2) view.setUint16(offset, value, true)
    else view.setUint32(offset, value, true)
    offset += size
  }
  return bytes
}

// files: [{ name, bytes }]
export function zip(files) {
  const body = []
  const directory = []
  let offset = 0
  for (const { name, bytes } of files) {
    const label = new TextEncoder().encode(name)
    // 버전, UTF-8 이름 표시, 압축 안 함, 시각, 1980-01-01, CRC, 크기 두 번, 이름 길이
    const common = [[2, 20], [2, 0x0800], [2, 0], [2, 0], [2, 0x21], [4, crc32(bytes)], [4, bytes.length], [4, bytes.length], [2, label.length], [2, 0]]
    const local = record([[4, 0x04034b50], ...common])
    directory.push(record([[4, 0x02014b50], [2, 20], ...common, [2, 0], [2, 0], [2, 0], [4, 0], [4, offset]]), label)
    body.push(local, label, bytes)
    offset += local.length + label.length + bytes.length
  }
  const size = directory.reduce((total, part) => total + part.length, 0)
  const end = record([[4, 0x06054b50], [2, 0], [2, 0], [2, files.length], [2, files.length], [4, size], [4, offset], [2, 0]])
  return new Blob([...body, ...directory, end], { type: 'application/zip' })
}
