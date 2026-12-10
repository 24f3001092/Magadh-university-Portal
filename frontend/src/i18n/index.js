import { createI18n } from 'vue-i18n'

const i18n = createI18n({
  legacy: false,
  locale: localStorage.getItem('lang') || 'en',
  messages: {
    en: {
      loginTitle: 'Login',
      identifier: 'Email or registration number',
      password: 'Password',
      login: 'Login',
      dashboard: 'Dashboard',
      welcome: 'Signed in as {name}',
      twoFaRequired: 'A two-factor code is required. Please log in from the main website.',
      loading: 'Loading…',
      empty: 'Nothing to show yet.',
    },
    hi: {
      loginTitle: 'लॉगिन',
      identifier: 'ईमेल या पंजीकरण संख्या',
      password: 'पासवर्ड',
      login: 'लॉगिन',
      dashboard: 'डैशबोर्ड',
      welcome: 'स्वागत, {name}',
      twoFaRequired: 'दो-चरणीय कोड आवश्यक है। कृपया मुख्य वेबसाइट से लॉगिन करें।',
      loading: 'लोड हो रहा है…',
      empty: 'अभी कुछ दिखाने को नहीं है।',
    },
  },
})

export default i18n
