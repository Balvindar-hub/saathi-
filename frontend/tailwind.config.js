/** Palette from the brief: ivory background, deep teal primary, saffron accent, red ONLY for emergency. */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        ivory: { DEFAULT: '#FBF6E9', deep: '#F1E8CF' },
        teal: { DEFAULT: '#0B5D5E', dark: '#073F40', soft: '#D3EAE6' },
        saffron: { DEFAULT: '#F0951C', deep: '#9A4A00', soft: '#FBE3BD' },
        ink: { DEFAULT: '#1B2626', soft: '#4A5757' },
        alarm: { DEFAULT: '#B3261E', dark: '#7F1A14', soft: '#FADAD7' },
      },
      fontFamily: {
        sans: ['"Noto Sans"', '"Noto Sans Devanagari"', 'system-ui', 'sans-serif'],
      },
      fontSize: { body: ['1.125rem', '1.7rem'], head: ['1.75rem', '2.25rem'] },
      minHeight: { tap: '64px' },
      minWidth: { tap: '64px' },
    },
  },
  plugins: [],
}
