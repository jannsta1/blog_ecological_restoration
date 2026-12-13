# installation

## dependencies

sudo apt-get update && sudo apt-get install -y graphviz  

## python 

uv pip install -r requirements.txt

## npm

### install tailwind
* npm install tailwindcss @tailwindcss/cli

To build the .css files from tailwind:
* npm run (watch) # to keep rebuilding the custom tailwind styles

NB. to see updates in chrome, disable cache (while devtools is open): https://stackoverflow.com/questions/20300400/google-chrome-css-doesnt-update-unless-clear-cache
 
# Setup

The user can setup the django settings.py to their preference, here we provide an overview of the envs that need to be set for some common use cases

## Envs

We recommend the use of the `direnv` package to store your envs in a local file .envrc. The listed environment variables are captured in `.envrc_template`. The user may wish to copy this file and save as `.envrc` (used by direnv).

# resources
* blog creation tutorial: https://www.youtube.com/watch?v=SQbe13IF3eM
* https://www.youtube.com/watch?v=qcJZN1pvG6A&list=PL0Zuz27SZ-6NamGNr7dEqzNFEcZ_FAUVX
* https://cookiecutter-django.readthedocs.io/en/latest/
* https://github.com/django/djangoproject.com
* using django with tailwind: https://medium.com/@bhuwan.pandey9867/django-with-tailwind-css-v4-5679d1f04b0d
* htmx: https://htmx.org/docs/#introduction
* htmx todo list: https://www.youtube.com/watch?v=XdZoYmLkQ4w
* django TV: https://djangotv.com/
* django podcasts: https://djangochat.com/episodes
* slugifying article ids: https://learndjango.com/tutorials/django-slug-tutorial#:~:text=The%20best%20solution%20is%20to,be%20applied%20to%20the%20serializer.
* icons: https://heroicons.com/
* django tables 2: https://enzircle.com/responsive-table-with-django-and-htmx

# django project examples
- compendium: https://github.com/wsvincent/awesome-django
- sentry: https://github.com/getsentry/sentry (bootstrap, agents)
- cookiecutter-django: https://github.com/cookiecutter/cookiecutter-django
- wagtail: (content management): https://github.com/wagtail/wagtail
- saleor: https://github.com/saleor/saleor (pytest, celery)
- jewly: https://github.com/m1ndvortex/jewely (pytest, celery, redis, documentation)
- some guys blog: https://github.com/gurmessa/my-portfolio/tree/main?tab=readme-ov-file and deployed: https://gurmessa.dev/
- physionet: https://github.com/MIT-LCP/physionet-build deployed: https://physionet.org/

# setting up postgres on qnap
https://rexbytes.com/2023/12/11/qnap-container-station-docker-setup-postgres/

## setup a supabase postgres project? 
https://supabase.com/pricing

## Docker secrets
https://docs.docker.com/engine/swarm/secrets/

## production setup
Docker, nginx, postgres and nginx: https://testdriven.io/blog/dockerizing-django-with-postgres-gunicorn-and-nginx/


# Testing

## Editing published posts

Staff users can select **Edit Posts** in the navigation and open a published post
in the existing editor. Each stage saves independently, and changes are visible
to readers immediately; the post remains published.

## Running all unit and integration tests

```bash
uv run pytest -m "not selenium"
```

## Running Selenium end-to-end tests

Selenium tests are marked with `@pytest.mark.selenium` and run in a separate step from the rest of the suite.
They require a Chrome or Firefox binary to be available.

**Chrome (headless, default)**
```bash
uv run pytest -m selenium --browser=chrome
```

If Chrome is not on your PATH, provide the binary path explicitly:
```bash
uv run pytest -m selenium --browser=chrome --chrome-binary /path/to/google-chrome
```

**Firefox (headless)**
```bash
uv run pytest -m selenium --browser=firefox
```

**Visible browser (useful for debugging)**
```bash
uv run pytest -m selenium --browser=chrome --headed
```

If no matching browser binary is found, affected tests are skipped with a clear reason rather than erroring.

## Failure artifacts

On test failure, a screenshot is saved to `test-artifacts/screenshots/`. In CI this folder is uploaded as the `selenium-artifacts` GitHub Actions artifact.

---

# Database management

## clear postgres DB
sudo su postgres
psql
DROP DATABASE eco_blog;  // clear current db
create database eco_blog with owner jan;  // create new db

## update diagram of database
dependencies: graphviz ||


# TODO
## new pages
- add "about the author" page
- add the "how tos" page
## essential features
- evaluate what happens on a fresh install - how do we create .env files? Where are the passwords stored?
## desirable features
- ingest - allow multiple transports to be ingested per trip
- overhaul blog upload page
- how organise blog, campaign, activity, travel
- ability to add links (e.g. to images) in blog? Also inline images?
- landing page photo? The one here is a nice example: https://www.wildlifetrusts.org/wildlife-explorer/wildflowers/ragged-robin
- article pagination?
- establish how to backup the data
---> pgdump to google bucket, weekly task?
---> how to store X previous backups?
---> alternative is export in the format we are uploading from at the moment?
## questions
- should all templates go either all into the common templates folder? Or all be in their own area?
## security
- update cors.json to remove localhost? Document what is needed for MEDIA in production
- upgrade to MFA login for blog admin. Use allauth?: https://docs.allauth.org/en/latest/introduction/index.html
- create non-root user for .prod Docker file
- review all TODOs
## Devops
- add coverage for github actions
- don't allow merge to main branch until pipeline passes
## testing
- selenium testing?
## tasks
- setup celery or similar for periodic tasks
- periodic task to remove empty folders on gcloud (e.g. if we've deleted blog records - the image folders persist)
## Low priority
- aria labels added
- make our own .svg icons for favicon.ico and website logo
- markdown preview added on upload post form
- optimise docker build further - multi stage build, Nuitka
- ensure that the cache is cleared when we update .css files
- handle image upload failure scenario
- rename SECRET_KEY -> DJANGO_SECRET_KEY
- interface with the tree species database: https://www.forestresearch.gov.uk/tools-and-resources/tree-species-database/
## refactoring
## Getting us on the internet
- verify postmaster: https://postmaster.google.com/managedomains?pli=1


## handle warning about GCP API error
/home/jan/dev/blog_ecological_restoration/.venv/lib/python3.13/site-packages/google/auth/_default.py:108: UserWarning: Your application has authenticated using end user credentials from Google Cloud SDK without a quota project. You might receive a "quota exceeded" or "API not enabled" error. See the following page for troubleshooting: https://cloud.google.com/docs/authentication/adc-troubleshooting/user-creds. 
  warnings.warn(_CLOUD_SDK_CREDENTIALS_WARNING)

**steps taken**
in terminal `gcloud auth application-default set-quota-project django-blog-data` which yielded:

``` bash
Credentials saved to file: [/home/jan/.config/gcloud/application_default_credentials.json]

These credentials will be used by any library that requests Application Default Credentials (ADC).

Quota project "django-blog-data" was added to ADC which can be used by Google client libraries for billing and quota. Note that some services may still bill the project owning the resource.
```


## Updating domain
### envs to update

### services to add new url to safe senders:
- update cors.json and then run -> gsutil cors set cors.json gs://django-blog-data
- update map apo https://console.cloud.google.com/google/maps-apis - see keys & credentials
- update mailgun

### Active urls
- www.jansweb.co.uk
- https://eco-blog-a5505b400183.herokuapp.com/

# deployment

## login to heroku (if not logged in already)
heroku git:remote -a eco-blog

## deploy main branch to heroku
git push heroku main
