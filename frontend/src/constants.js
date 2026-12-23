const steps = [
  {
    number: "01",
    title: "Paste the long url",
    body: "Drop in any web address. The longer and uglier it is, the better the before picture.",
  },
  {
    number: "02",
    title: "Make it yours",
    body: "Add a title so you recognise it later, pick a custom 6-character alias, or set an expiry date.",
  },
  {
    number: "03",
    title: "Share it anywhere",
    body: "Send the short code in a message, a post, or print. Anyone who opens it lands on your destination.",
  },
];

const features = [
  {
    name: "Custom aliases",
    body: "Claim a memorable 6-character code instead of a random one. Letters, digits, dashes, and underscores.",
  },
  {
    name: "Titles",
    body: "Give every url a human label, so your dashboard reads like a list of projects, not a pile of URLs.",
  },
  {
    name: "Expiry dates",
    body: "Set a deadline on time-sensitive urls. After it passes, the short url stops redirecting.",
  },
  {
    name: "Your dashboard",
    body: "Every url you create lives in one place, tied to your account and listed newest first.",
  },
  {
    name: "Public redirects",
    body: "Visitors never need an account. Opening a short url always lands directly on the destination.",
  },
];

const faqs = [
  {
    question: "Is Shortli free?",
    answer:
      "Yes. Shortli is free to use: create an account and start shortening urls right away.",
  },
  {
    question: "Do I need an account to create a short url?",
    answer:
      "No. Paste a url on the home page and get a short link right away. Guest links expire after 24 hours and cannot use custom aliases. Create a free account to keep your urls in a dashboard, set titles and expiries, and pick your own aliases. Anyone with a short url can open it without signing in.",
  },
  {
    question: "Can I choose my own short code?",
    answer:
      "Yes. When you create a code you can supply a custom alias of exactly 6 characters: letters, digits, a dash, or an underscore. If someone already took it, you will get a conflict response and can pick another.",
  },
  {
    question: "What is the title field for?",
    answer:
      "The title is an optional label you give a url when creating it. It shows in your dashboard in place of the raw long URL, so a list of urls stays readable.",
  },
  {
    question: "Can a short url expire?",
    answer:
      "Yes. You can set an optional expiry date on a url. Once that moment passes, opening the short url returns a not-found response instead of redirecting.",
  },
  {
    question: "What happens when someone clicks my short link?",
    answer:
      "They are redirected straight to the long URL it points to. No interstitial page, no countdown, no extra clicks.",
  },
];

export { steps, features, faqs };
