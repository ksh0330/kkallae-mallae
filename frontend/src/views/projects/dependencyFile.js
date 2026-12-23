// 올릴 수 있는 의존성 파일. 지원 형식을 안내하는 화면과 업로드는 모두 이 값을 쓴다.
// 크기는 서버의 projects/validators.py와 같다. 줄 수와 글자 형식은 서버가 확인한다.
export const DEPENDENCY_FILE = {
  name: 'requirements.txt',
  extensions: ['.txt'],
  maxBytes: 100 * 1024,
  hint: '.txt(UTF-8) · 100KB, 100줄까지',
}
