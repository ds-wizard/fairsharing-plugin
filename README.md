# DSW FAIRsharing Plugin

_FAIRsharing standards, databases and policies in the questionnaire: search follows the policies
chosen in the project, and a compliance check shows what those policies recommend._

Plugin UUID: `2a5df1ea-5100-4fad-8973-672febbb27e6`

Status: prototype.

## Using the plugin

The plugin adds two things to the wizard: a knowledge model integration, which searches FAIRsharing
from a question, and a project action, which checks the project against its policies.

### In a knowledge model

1. In the knowledge model editor, choose **Add integration** and set its **Type** to **Plugin**.
2. Give it a **Name** and choose **FAIRsharing** as the **Plugin**.
3. Choose the **FAIRsharing registry** to search: standards, databases, policies or collections.
4. Under **Chosen policies**, choose how the policies in the project shape the search (see below).
5. Add a question of type **Integration** and choose the integration in it.

![The settings of a FAIRsharing integration in the knowledge model editor](docs/km-editor.jpg)

| Chosen policies | What the question offers |
|---|---|
| Search all records | A plain FAIRsharing search. Use this for the policy question itself. |
| Show records of the chosen policies first | The same search, with the records the chosen policies recommend marked and listed first. |
| Offer only records of the chosen policies | Only what the chosen policies recommend, listed before anything is typed. |

The last two need a question where the policies are chosen, so add an integration for the **Policies**
registry too. To allow several policies, put that question in a list of items. It can be anywhere in the
knowledge model: the plugin looks at all replies in the project.

Not every policy recommends something: in December 2026, 252 of the 450 policies in FAIRsharing
recommended a standard or a database. With any other policy, "Offer only records of the chosen policies"
offers nothing, so prefer "Show records of the chosen policies first" unless the choice must be limited.

To try the questions, create a project. The search does not work in the editor's **Preview**, where it shows
"FAIRsharing search is not available": the service reads the project for every search, and a preview has none.

`km/` has a small test knowledge model with all three settings.

### In a project

1. Choose the policies that apply to the project first.
2. In the questions on standards and databases, type a name or an abbreviation and **Choose** a record.
   A green label names the policy that recommends it.
3. Run **Actions → FAIRsharing compliance**. For each chosen policy, it lists the recommended records
   and says which are in the project.

![Search results, with the record recommended by the chosen policy first](docs/search.jpg)

![The compliance check of one policy](docs/compliance.jpg)

"Not chosen" is not an error: a policy can recommend over a hundred databases, and a project needs only
those that suit its data. The check sees only answers given with this plugin, not those typed as text or
chosen with another integration.

### In a document template

The text of a reply is a link to the record's DOI. Its `raw` value has `source` (always `fairsharing`),
`id`, `doi`, `name`, `abbreviation`, `registry` and `homepage`. `homepage` can be `null`: FAIRsharing does not
return it for records that come from a policy rather than from the search.

### In the settings

An administrator can set the FAIRsharing key in **Administration → Settings → Plugins → FAIRsharing**:

1. Enter the key and choose **Test and use this key**. The plugin runs a search and a policy lookup with it.
2. If the key works, **Save** the settings.

**Test connection** checks the saved key at any time, or the service's default key when none is saved.
**Remove key** goes back to the default key.

The wizard sends plugin settings to every signed-in user, so the key is stored there only encrypted, and only
the service that encrypted it can read it, for the same wizard address. Only those who may change the
settings of the organization can test and set a key; an administrator of a single workspace cannot.

## How to Install

The plugin needs its service: without it, the search and the compliance check only report that they are not
available.

1. Get a GraphQL key from FAIRsharing. It can be set for the service or in the [settings](#in-the-settings).
2. Run the service with the [configuration](#service-configuration) below, reachable from the browser at
   `/gateway/plugins/2a5df1ea-5100-4fad-8973-672febbb27e6` on the wizard's address.
3. Install the plugin as described on the
   [Plugins](https://guide.ds-wizard.org/en/latest/more/self-hosted-dsw/configuration/plugins.html) page of the
   DSW Guide.

TODO: how the service is deployed behind the gateway is not decided or tested yet.

### Service configuration

| Variable | Meaning |
|---|---|
| `FAIRSHARING_API` | FAIRsharing API, `https://api.fairsharing.org` by default |
| `FAIRSHARING_GRAPHQL_KEY` | the default GraphQL key issued by FAIRsharing (an account's login is not enough), used when the settings have none |
| `FAIRSHARING_ENCRYPTION_KEY` | encrypts the keys in the settings; without it, no key can be set there. If it changes, the keys must be entered again |
| `WIZARD_API_URLS` | comma-separated wizard API URLs the service may send the user's token to; `*` allows any |

Generate the encryption key with `openssl rand -base64 32 | tr '+/' '-_'`.

## How it is built

- `plugin/`: the front end (React, `@ds-wizard/plugin-sdk`). It calls the service at `__API_URL__`
  (the wizard's gateway in production, `http://localhost:8000` in development) with the project UUID, the
  wizard API URL and the signed-in user's token.
- `service/`: FastAPI. It reads the project's replies from the wizard as that user, and queries the
  FAIRsharing GraphQL API with a key (`X-GraphQL-Key`), its own or the encrypted one from the settings, which
  comes with each request. Search results are
  cached for 5 minutes, policy records for an hour.
- `km/`: `build.py` generates `dsw.fairsharing-test_0.1.0.km`, a small test KM (metamodel 21) with a list
  of policies and a list of datasets with a standard (`boost`), another standard (`none`) and a
  repository (`only`).

In the code, the three "Chosen policies" settings are `none`, `boost` and `only`, in the order of the table above.

## Development

Service (needs [`uv`](https://github.com/astral-sh/uv)):

```bash
cd service
cp .env.example .env   # fill in the FAIRsharing GraphQL key and the wizard API URL
make install
make dev               # http://localhost:8000
make test lint typecheck
```

Plugin:

```bash
cd plugin
npm install
npm run dev            # serves dist/ on http://localhost:4173
# SERVICE_URL=http://localhost:8001 npm run build:dev   # service on another port
npm run build
```

Test KM: `python3 km/build.py`, then import `km/dsw.fairsharing-test_0.1.0.km` into a wizard that has the
plugin installed. For a wizard on KM metamodel 20 (5.0 and 5.1), build it with `python3 km/build.py 20 OUT.km`.

A local wizard loads the plugin from a row in its `plugin` table (`uuid`, `url` of the served `dist/`,
`enabled`, `tenant_uuid`).

## Changelog

### 0.2.0

- The FAIRsharing key can be set in the plugin settings, where it is stored encrypted.
- The settings can test the connection to FAIRsharing.

### 0.1.1

The service works in the wizard gateway, where every search failed.

### 0.1.0

Initial prototype.
