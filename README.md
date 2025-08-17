# Procrastinope

**A tool that blocks distracting websites to help you stay focused.**

Procrastinope is designed for anyone who struggles with distractions. Unlike [Cold Turkey Blocker](https://getcoldturkey.com/), it's entirely open source and focuses on core functionality: blocking websites and requiring random strings to disable blocks. Because it's open source, you don't have to trust that a third party isn't monitoring your web traffic.

## How It Works

This demo shows the core Procrastinope workflow:
- **Creating block lists** and adding websites to them
- **Enabling blocks** to start website blocking 
- **Visiting a blocked website** and seeing the block in action
- **Removing a website from a block list** (requires solving a challenge)
- **Enabling auto-restart protection** to prevent system bypass attempts
- **Increasing challenge difficulty** from 1 to 3 characters (in practice, you'd use larger numbers like 64)

![Procrastinope Demo](assets/demo.gif)

## Quick Start

### Prerequisites

Make sure you have [uv](https://docs.astral.sh/uv/getting-started/installation/) installed.

### Installation

```bash
uv sync
```

### Running the application

```bash
sudo ./scripts/start.sh
```

This will start the server. Visit http://localhost:8000 for the web interface and http://localhost:8000/docs for the API documentation.

## Development

#### Features

- Block distracting websites across all browsers
- Web-based interface for managing block lists
- REST API for managing block lists and settings

#### Requirements

- Blocks are indefinite with no time limits
- Which websites are blocked are defined in a "block list"
- Block lists can be toggled on/off by typing in a random character string challenge
- User is able to configure the difficulty of a random string challenge by altering the length of character sequence, which must be at least 1 and at most 128
- User _cannot_ copy and paste a string in when solving the challenge; they must type it (otherwise its trivial to solve)
  - Paste events (Ctrl+V, Cmd+V, right-click paste) are blocked on the challenge input field
  - Input validation prevents sudden text length jumps that indicate paste attempts
  - Clear error messages inform users that manual typing is required
- User should be able to add websites to a block list without solving the challenge
- User should _not_ be able to remove a website from an enabled block list without solving the challenge
- User should be able to remove a website from a disabled block list without solving the challenge
- User should _not_ be able to turn a block list off without solving the challenge
- User should be able to delete a disabled block list without solving a challenge
- User should _not_ be able to delete an enabled block list without solving the challenge
- User should be prompted for confirmation before deleting any block list to prevent accidental deletions
- User should be prompted for confirmation before deleting any website to prevent accidental deletions
- User should be able to _increase_ the challenge difficulty (length) without solving a challenge
- User should _not_ be able to _decrease_ the challenge difficulty (length) without solving the challenge
- User interface is a clean intuitive HTML page styled with tailwindcss

#### Creating Block Lists
- There's an option to add, update and delete block lists
- Block lists must be given a unique name (e.g., "Social Media", "News", etc.)
- Block lists contain websites to block
- Toggle the block list on/off

#### cURL Usage Examples

The web interface provides an intuitive way to manage block lists.
For advanced usage, you can also interact directly with the API:

```bash
# List all block lists
curl http://localhost:8000/blocklists

# Create a new block list
curl -X POST http://localhost:8000/blocklists \
  -H "Content-Type: application/json" \
  -d '{"name": "Social Media", "type": "website"}'

# Add an item to a block list
curl -X POST http://localhost:8000/blocklists/Social%20Media/items \
  -H "Content-Type: application/json" \
  -d '{"item": "facebook.com"}'

# Enable a block list
curl -X PUT http://localhost:8000/blocklists/Social%20Media/enable

# Synchronize blocks with the system
curl -X POST http://localhost:8000/sync
```

#### Notes
- Only macOS is supported; a warning should be thrown if the user is running Linux or Windows.

## License

MIT
