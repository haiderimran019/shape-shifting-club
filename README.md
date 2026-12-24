# Shape Shifting Club

The website for a fitness coach in Pakistan. Visitors pick a workout or meal plan, or book a call, and order on WhatsApp.

**Live site:** [shapeshiftingclub.vercel.app](https://shapeshiftingclub.vercel.app/)

![Home page of the Shape Shifting Club website](docs/screenshot.png)

## What you can do

- Compare the plans and add them to a cart. Two single plans turn into the cheaper bundle.
- Send a ready-written order to the coach on WhatsApp, then see the payment details.
- Book a one hour call by picking a day and a time.
- Switch between light and dark mode. On phones, a tab bar sits at the bottom.

## How it works

The site is plain HTML, CSS and JavaScript. It has no framework and nothing to install.

- `pages/` holds the text of each page. `tools/build.py` adds the shared head and writes the finished HTML files.
- `js/main.js` holds the prices, cart and forms. The cart is saved in the visitor's own browser.
- Each order opens WhatsApp. A copy goes to a Google Sheet through a small Apps Script, which works out the price again on its side. See the [order log notes](Hasnains%20Website/backend/SETUP.md).
- `vercel.json` publishes the site folder and sets the security headers.

## Run it

You need Python 3.

```sh
cd "Hasnains Website"
python3 -m http.server 8000
```

Open [localhost:8000](http://localhost:8000). Take care: a completed order form writes to the real order sheet, even from your computer. To test it safely, empty `ORDER_ENDPOINT` in `js/config.js` first.

After a change, rebuild and check:

```sh
python3 tools/build.py
python3 tools/check.py
```

The check stops you when a price differs between the cart, the page text and the order script. It also finds broken links, pages you forgot to rebuild and images with no description.

## Limits

- There is no online payment. Customers pay by wallet or bank transfer and send a screenshot.
- The site cannot tell whether the WhatsApp message was sent, or whether the sheet saved the order.
- Prices live in two places, the site and the Apps Script. The check compares the copies in this repo, not the script that is running at Google.
- The Results page shows no client photos yet. They are added in `js/results.js` when clients agree.

## Licence

The code is under the [MIT licence](LICENSE).
