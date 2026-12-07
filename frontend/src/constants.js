const steps = [
  {
    number: "01",
    title: "Paste the long link",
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
    body: "Give every link a human label, so your dashboard reads like a list of projects, not a pile of URLs.",
  },
  {
    name: "Expiry dates",
    body: "Set a deadline on time-sensitive links. After it passes, the short link stops redirecting.",
  },
  {
    name: "Your dashboard",
    body: "Every link you create lives in one place, tied to your account and listed newest first.",
  },
  {
    name: "Public redirects",
    body: "Visitors never need an account. Opening a short link always lands directly on the destination.",
  },
];

const faqs = [
  {
    question: "Is Shortli free?",
    answer:
      "Yes. Shortli is free to use: create an account and start shortening links right away.",
  },
  {
    question: "Do I need an account to create a short link?",
    answer:
      "Yes. Links are created from your account, so everything you shorten shows up together in your dashboard. Anyone with a short link can open it without signing in.",
  },
  {
    question: "Can I choose my own short code?",
    answer:
      "Yes. When you create a link you can supply a custom alias of exactly 6 characters: letters, digits, a dash, or an underscore. If someone already took it, you will get a conflict response and can pick another.",
  },
  {
    question: "What is the title field for?",
    answer:
      "The title is an optional label you give a link when creating it. It shows in your dashboard in place of the raw long URL, so a list of links stays readable.",
  },
  {
    question: "Can a short link expire?",
    answer:
      "Yes. You can set an optional expiry date on a link. Once that moment passes, opening the short link returns a not-found response instead of redirecting.",
  },
  {
    question: "What happens when someone clicks my short link?",
    answer:
      "They are redirected straight to the long URL it points to. No interstitial page, no countdown, no extra clicks.",
  },
];

export { steps, features, faqs };
