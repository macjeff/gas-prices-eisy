# Gas Prices for eisy

NEW in 1.1: Now supports UD Mobile and Alexa direct alerts (requires the [Alexa Devices plugin](https://github.com/macjeff/alexa-devices-eisy)).

See the cheapest regular, midgrade, premium and diesel near your ZIP code, with station name, address, miles and price age (needs your own Google key). Also shows the weekly average for all four fuels in your state or region, with the change over a week, month and year (needs a free EIA key). United States only.

**About the Google key:** Google asks for billing details and a card. The plugin never makes more than 4 lookups a day or 100 a month, well under Google's free 1,000. Without a Google key the averages still work.

![The Regular Gas node on the eisy](gas_prices_node.png)

## Get it

In eisy-ui open Plugins, add a Store plugin, and pick **Gas Prices** (author macjeff). 7-day free trial, then $5.

## How it works

**Area covered:** The average for your state or region, not one county or station. Set **area** to another state, or US, to change it.

The cheapest station is searched near your ZIP code.

### Set it up
1. Get a free key at https://www.eia.gov/opendata/register.php (it arrives by email).
2. Type it in **api_key** and your 5 digit ZIP code in **zip_code**.
3. Press **Save Changes**, then wait a minute.

### What you will see
- **Cheapest Gas (regular), Cheapest Midgrade, Cheapest Premium and Cheapest Diesel**: each shows status, the lowest price for that grade found near your ZIP code (so the station can differ by grade), station name, address, miles away, how many hours old the price is, the source, Google Maps, and Lookups This Month. One lookup fills all four. Google gives one price per grade at each station and does not say cash or credit, and a price can be old, so check Price Age.
- **Regular Gas, Midgrade Gas, Premium Gas and Diesel**: Up, Down or Steady since last week, price per gallon, the change over a week, month and year, the U.S. average, the area the price is for and the week it is for.

The four fuel nodes are **weekly averages for a state or region**, not the price at one station. The EIA has its own numbers for CA, CO, FL, MA, MN, NY, OH, TX and WA; other states use their region. Diesel is by region except in California.

### Buttons on the controller
- **Update Now**: check again right away. It checks by itself every 6 hours.
- **Restart Plugin**: restarts the plugin if it stops updating.

### If it stops updating
Press **Restart Plugin**. The plugin also writes the time of each good update to persist/last_poll_ok, which a watch plugin can read.

### Make alert programs
- **If** Regular Gas Price is Up, **Then** send your notification.
- **If** Regular Gas Price Per Gallon ($) is less than 3.00, **Then** send your notification.

### Settings
- **api_key**: your free key. Go to https://www.eia.gov/opendata/register.php, enter your email, and the key arrives by email. Paste it here.
- **zip_code**: your U.S. ZIP code, used to find your state. It is sent once to the free zippopotam.us service.
- **area**: optional. Blank uses your state. Or type another state such as TX, or US for the national average.
- **google_key**: optional, for the cheapest station. Blank leaves the averages working.

### Get a Google key (for the cheapest station)
About 10 minutes, on a computer. Google's menu names can differ a little.

**Before you start**
- Use a **personal** Google account, not a work, school or business account.
- Google asks for your billing details and a card. Sign up with the **Start free** button.
- The plugin limits its lookups to well under Google's free amount, so it should not cost you anything.

1. Go to https://console.cloud.google.com and sign in with your Google account. Check the picture at the top right: it must be the account you want to be billed. On first use, choose your country, tick the Terms of Service box and press **Agree and continue**. You do not need the Free Trial banner.
2. At the top left, click the project picker, then **New Project**. Name it eisy gas. Press **Create**, wait about half a minute, then select that project.
3. Press **Start free** at the top of the page. (The same form is under the menu, **Billing**, **Add billing account**.) Choose your country, press **Agree & continue** or **Continue**, then enter your name, address and card. Then check under **Billing** that the billing account is linked to the eisy gas project. If it says you need additional access, wait a minute and go to https://console.cloud.google.com/billing .
   - Google starts a 90 day free trial. **Before it ends, activate the full pay-as-you-go account**, or the key stops working. Activating is not a charge: after the trial, 1,000 lookups a month are still free and the plugin uses about 62.
4. Open the menu, **APIs & Services**, **Library**. Search for **Places API (New)**, open it and press **Enable**. Pick the one that says (New).
5. Open **APIs & Services**, **Credentials**. Google usually makes a key for you, called **Maps Platform API Key**. If there is none, press **Create credentials**, **API key**.
6. Click the key's name. Under **APIs that can be accessed using this key**, open the list, untick everything except **Places API (New)**, press **OK**, then **Save**. Leave application restrictions at None.
7. Set a $1 alert: **Billing**, **Budgets & caps**, **Create budget**. Choose **Alerts only**, give it a name, press **Next** twice, type **1** as the amount, press **Next**, then **Finish**. Google emails you if anything is ever charged.
8. Go back to **APIs & Services**, **Credentials**, press **Show key**, and copy it.
9. In the eisy, open this plugin's **Configuration** page. Paste the key into the empty box beside **google_key**. (**api_key** is a different key, your free EIA key. Leave it.) If there is no google_key row, press **Add Configuration Parameter**, type google_key in the left box and paste the key in the right box.
10. Press **Save Changes** below the list. Do not reload the page before saving, or the pasted key is lost.
11. Between 8 AM and 6 PM the plugin looks right away: open **Cheapest Gas** and check that Status says **Price Found**. At other times it waits for 8 AM. If it says Google Refused The Key, wait 5 minutes, check the key, then press **Restart Plugin**.
12. **After you activate the full account** (before the 90 days end): open **APIs & Services**, **Places API (New)**, **Quotas**, and set **SearchTextRequest per day** to **10**. During the free trial Google does not let you change it, and nothing is charged during the trial.

Keep the key private. Do not post it or send it to anyone.

### Limits and cost
- Google gives 1,000 of these lookups free each month. The plugin checks at 8 AM and 5 PM, about 62 a month, plus once when it restarts or you save a new key or ZIP code between 8 AM and 6 PM.
- It never makes more than 4 lookups a day or 100 a month, counting failed ones, and it does not retry. At the limit the averages keep working.
- The plugin can only limit its own lookups. Deleting and reinstalling it resets its count, and other use of the same key is not counted. Use this key only for this plugin and set the daily quota in step 12.
- Google charges your card for use over its free amount (today $40 per 1,000 lookups; Google can change its prices). The plugin stays at or under 100 a month, so with this key used only here, it should not be charged.
- The eisy may keep a history of values, and Google limits storing station names and addresses, so do not log or export them.

United States only. Station data: Google Maps. Averages: U.S. Energy Information Administration. This product uses the EIA API but is not endorsed or certified by the EIA.

FULLY COMPATIBLE WITH NEW EISY PLUGINS.

## Phone alerts (UD Mobile)

Supports direct UD Mobile alerts, with no program to write: a gas price changing and the connection being lost. Off until you turn them on.

1. On your phone, install the UD Mobile app, sign in to this eisy and allow notifications.
2. In this plugin's Configuration, add a custom parameter named `phone_alerts` with the value `yes`, and Save.
3. Optional: to alert one UD Mobile group only, add `alert_group` with the group's name exactly as UD Mobile shows it.
4. Optional: add `alert_skip` with the alerts you do not want, separated by commas: price, connection.
5. Reload the eisy page, open the Gas Prices Controller node and press **Send Test Alert**.

## Alexa alerts

Supports Alexa alerts (requires the Alexa Devices plugin): your Echo or speaker group says the same alerts. Off until you turn them on.

1. Install **Alexa Devices**, version 2.2 or newer, from the eisy plugin store, and sign it in to Amazon. Page: https://github.com/macjeff/alexa-devices-eisy Forum: https://forum.universal-devices.com/topic/47873-alexa-devices-21-speaks-for-other-plugins/
2. In this plugin's Configuration, add `alexa_alerts` with the value `yes`, and Save.
3. Choose the Echo or speaker group: which Echo or speaker group speaks. Leave it empty and every Echo speaks. To use one, type its **name** (for example `Kitchen`) or its **number** (for example `5`). Capitals, spaces and apostrophes do not matter: `Jeffs office` finds Jeff's office. Names need Alexa Devices 2.2 or newer. See "Pick which Echo speaks" below for how to find the name and the number.
4. Optional: `alexa_message` for your own wording, with {what} where the alert goes. Start it with `[announce]` for a chime.
5. Press **Send Test Alert**. The Echo says it within a few seconds.

### Pick which Echo speaks

By default every Echo speaks. To use just one:

1. In eisy-ui, open the **Alexa Devices** plugin and click its **Announcements** node.
2. Press **Set Target**. The list shows every Echo and speaker group with its number, like **Kitchen (5)** or **Jeffs office (11)**. Do not choose one; just read it and close the list.
3. Open this plugin's **Configuration** page, add the setting **alexa_device**, and type the name (`Kitchen`) or the number (`5`). Press **Save**.
4. Press **Send Test Alert** on this plugin's controller node and listen. The Echo you picked should speak.

Good to know:
- A name or a number both work. Names are easier to read; numbers are shorter.
- If two Echos have similar names, type the whole name. A name that fits two Echos is refused, and the log says so.
- If the name matches no Echo, nothing is spoken and the log says "no Echo called ...". Check the spelling against the Set Target list.
- Speaker groups work too, so one group can reach many Echos.
- If you ever delete and reinstall Alexa Devices, names keep working, but numbers might change. Check the Set Target list again.
- To pick the Echo for one message only, start `alexa_message` with `[device Kitchen]` or `[device 5]`. Start it with `[announce]` for the announcement chime. You can use both: `[device Kitchen] [announce] Heads up. {what}`.

`alert_skip` applies to both. Alerts are checked once a minute, starting a few minutes after the plugin starts. They are extra notice only.

## Plugin notices

The messages this plugin shows on its own page about a problem (a failed sign-in, a lost connection and the like) can also alert you. Each is a separate setting, off until you add it: add a custom parameter named `Alert on plugin problem to UD Mobile` with the value `yes`, and/or one named `Alert on plugin problem to Alexa` with the value `yes`, then Save. Optional: `notice_group` sends the UD Mobile ones to another group than `alert_group`. Each problem is sent once, when it first appears.

## Changelog

### 1.1.1 - December 30, 2026

- The Echo for Alexa alerts can be chosen by its name (for example Kitchen) or its number. The Alexa instructions are rewritten step by step. Names need Alexa Devices 2.2 or newer.

**1.0.1 - 12/25/2026**
- A message you cleared no longer comes back, and reaching the lookup limit no longer puts a message on the page (Status still says it).

**1.0.0 - 12/25/2026**
- First release.
