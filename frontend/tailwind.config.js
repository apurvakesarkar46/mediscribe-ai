/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        medical: {
          50: '#EEF4FF',
          100: '#DCE8FF',
          200: '#BFD5FF',
          500: '#2563EB',
          600: '#0F62FE',
          700: '#0B4FD1',
          800: '#0A3EA3',
          900: '#0F295C',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'Segoe UI', 'sans-serif'],
      },
      boxShadow: {
        card: '0 1px 3px rgba(15, 23, 42, 0.05), 0 4px 16px rgba(15, 23, 42, 0.04)',
        soft: '0 8px 30px rgba(15, 98, 254, 0.08)',
      },
    },
  },
  plugins: [],
};
