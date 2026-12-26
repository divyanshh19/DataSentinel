import {defineConfig} from '@playwright/test'
export default defineConfig({timeout:150000,expect:{timeout:30000},use:{baseURL:process.env.BASE_URL||'http://127.0.0.1:5173',channel:process.env.CHROME_CHANNEL||'chrome',viewport:{width:1440,height:950}}})
