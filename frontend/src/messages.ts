/**
 * Every message the SPA shows to a person.
 *
 * Rule: no literal text in components. If a string differs per environment or build, it comes from
 * `import.meta.env`; otherwise it lives here. Reading this file should tell you everything the
 * product says without opening a single screen.
 */

export const messages = {
  app: {
    kicker: "life-rpg",
    name: "questline",
  },

  login: {
    subtitle: {
      signin: "Sign in to pick up where your streak left off.",
      signup: "One account. Daily quests, one boss per week.",
    },
    emailLabel: "Email",
    passwordLabel: "Password",
    passwordHint: (min: number) => `At least ${min} characters.`,
    submit: {
      signin: "Sign in",
      signup: "Create account",
      pending: "Working…",
    },
    switchPrompt: {
      signin: "New here?",
      signup: "Already have an account?",
    },
    switchAction: {
      signin: "Create an account",
      signup: "Sign in",
    },
    errors: {
      tooShort: (min: number) => `Use at least ${min} characters.`,
      emailTaken: "That email is already registered. Sign in instead.",
      wrongCredentials: "Wrong email or password.",
      invalidInput: "Check the email format and the password length.",
      refused: (status: number) => `The server refused the request (${status}).`,
      networkSignup: "Could not create the account. Check the connection and try again.",
      networkSignin: "Could not reach the server. Check the connection and try again.",
      sessionEnded: "Your session ended. Sign in again.",
    },
  },

  shell: {
    nav: {
      today: "Today",
      week: "Week",
      soon: "soon",
    },
    weekTooltip: "Unlocks with quests",
    signOut: "Sign out",
    api: {
      up: "api up",
      down: "api down",
      pending: "api …",
    },
  },

  today: {
    kicker: "today",
    heading: "Nothing is generated yet",
    body: "Quests arrive with the next slice: a weekly set generated once, then made visible here each morning at 04:00 Moscow time. Checking one off will earn XP and damage the weekly boss.",
    signedInAs: "signed in as",
    dailyTarget: "daily target",
    earnedToday: "earned today",
    xp: (value: number) => `${value} xp`,
  },

  week: {
    kicker: "week",
    heading: "Unlocks with quests",
    body: "The boss bar, the streak and the XP curve all read the ledger. Until quests exist the ledger is empty, so this tab stays closed.",
  },
} as const;
