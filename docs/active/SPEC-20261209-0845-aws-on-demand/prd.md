# PRD: Explore in the browser

## Overview

A page at opentelescope.click where anyone finds a real JWST or Hubble image by the name of an object and sees it, with nothing to install. Today the only way to use OpenTelescope is the command line: a visitor who copied the landing's example got `command not found` (2026-12-18). Students, teachers and amateur astronomers are the main audience, and many of them will never open a terminal.

## Goals

- A first-time visitor goes from opening the page to seeing an image in under 2 minutes, with no instructions.
- An image somebody already asked for appears in under 2 seconds; a new one in under 60 seconds for files up to 500 MB.
- The service costs at most US$ 25 per month: the owner is warned at US$ 10, and new work stops at US$ 25.
- Every image shows where its data came from and how to get the original file.

Measured by: number of searches and previews per month, share of previews that fail, and monthly cost. No visitor is tracked individually.

## User Stories

- As a student, I want to type "M16" and see what JWST observed, so that I can pick data for my project.
- As a teacher, I want a link that opens the same image, so that my whole class sees it at once.
- As an amateur astronomer, I want to download the picture with its credit, so that I can share it properly.
- As a curious visitor who knows no object names, I want suggestions, so that I can start without typing.
- As a developer or researcher, I want the command that reproduces the image and the link to the original file, so that I can continue on my own computer.
- As a visitor, when an image is too large, missing, or the archive is slow, I want to know what happened and what to do next.
- As the owner, I want a spending ceiling that holds without me watching it.

## Core Features

### Search

Finds observations of an object in one telescope's public archive. It is the entry point, so it must work without astronomy vocabulary.

- **FR-1**: The visitor chooses JWST or Hubble and searches by object name.
- **FR-2**: The page offers suggested objects that start a search with one click, each known to return viewable images.
- **FR-3**: Each result shows the instrument, filter, observation date and file size, in plain words where possible.
- **FR-4**: Results that can be viewed come first. Results without an image to show are left out, and the page says how many.
- **FR-5**: An unknown object, or one without images, gets a clear message and the suggestions.

### Preview

Turns the chosen observation into a picture.

- **FR-6**: Choosing a result shows its image in the site's colors, labelled as false color.
- **FR-7**: The visitor sees that the image is being prepared, and for how long that usually takes.
- **FR-8**: An image is prepared only once; later visitors get the stored one.
- **FR-9**: Results above a size limit (initially 2 GB) stay in the list with an explanation, the link to the original file and the command to make the image locally. No image is prepared for them.
- **FR-10**: An image that cannot be prepared gets a message in plain language and the same alternatives as FR-9.

### Take it with you

- **FR-11**: The visitor downloads the image as a PNG file.
- **FR-12**: The address of the page identifies the search and the image, so that a copied link opens the same view.
- **FR-13**: Every image shows its data credit, telescope, instrument, filter, date and observation identifier.
- **FR-14**: Every image links to its original file in the public archive.
- **FR-15**: Every image shows the commands that reproduce it locally, starting with the installation.

### Cost and abuse protection

- **FR-16**: The owner gets an e-mail when the month's cost reaches US$ 10.
- **FR-17**: At US$ 25 in a month, new searches and new images stop by themselves until the next month or until the owner turns them on. The landing and the images already prepared stay available.
- **FR-18**: While FR-17 is in effect, the page explains it and points to the command line.
- **FR-19**: One visitor cannot use up the service: excessive requests are refused with a message.
- **FR-20**: The owner can turn the search off and on at any time without affecting the landing.

## User Experience

**Main flow:** landing → "Explore" → choose a telescope → type a name or pick a suggestion → list of results → image → download, share or continue on the computer.

- The page exists in Portuguese, Spanish and English, with the same look as the landing; the language switcher keeps the search and the image.
- The landing links to it from the first screen.
- Waiting is expected: a search in the archive takes about 10 seconds when nobody has made it before. The page always shows progress and never looks frozen.
- Works on a 360 px phone and on slow connections; images are sized for the screen.
- WCAG 2.2 AA: full keyboard use, visible focus, progress and errors announced to screen readers, contrast as on the landing. Alternative text names the object, telescope, instrument and filter.

## High-Level Technical Constraints

- Data come from the public archives at MAST (STScI). The site never looks official and keeps the non-affiliation notice.
- Runs in the owner's AWS account, next to the public copies of the data, isolated from the other sites there.
- Uses the project's own package for search and preview: no second implementation.
- No login, no cookies, no personal data stored.
- No science file is stored by the project; only prepared images and search results.
- The package, the notebooks and the landing keep working with this service turned off.
- AWS cost figures lag by several hours, so the US$ 25 ceiling also needs limits that act immediately (FR-17, FR-19).

## Out of Scope

- Roman: where its data sits in the public cloud is not confirmed. It comes in a later version.
- TESS, Gaia, Euclid, SDSS and Rubin.
- Choosing colors, contrast or scale; combining filters into one color image.
- Search by coordinates, program or date; advanced filters.
- Accounts, favorites, history, comments.
- Downloading science files through the site.
- Preparing images above the size limit in advance.
