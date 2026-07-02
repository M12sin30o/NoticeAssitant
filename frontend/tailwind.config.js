/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        cream: {
          50: '#FFFDF7',
          100: '#FDF8ED',
          200: '#F9F0DC',
          300: '#F2E5C7',
        },
        bupt: {
          red: '#A3262A',
          'red-dark': '#871F23',
          'red-light': '#C44B4F',
        },
      },
    },
  },
  plugins: [],
}
