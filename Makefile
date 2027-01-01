PREFIX  ?= /usr
DESTDIR ?=
DATADIR  = $(PREFIX)/share
ID       = io.github.ramosbiro.TuxJoy
VERSION := $(shell sed -n 's/^__version__ = "\(.*\)"/\1/p' tuxjoy/__init__.py)
APP      = $(DESTDIR)$(DATADIR)/tuxjoy/tuxjoy
PYTHON  ?= /usr/bin/python3

.PHONY: check demo install dist deb rpm site clean

check:
	$(PYTHON) -m unittest discover -s tests

demo:
	$(PYTHON) -m tuxjoy --demo

# The helper runs as root, so it and the profiles must belong to root: there is no installation in a home folder.
install:
	install -d $(APP)/devices $(APP)/web $(DESTDIR)$(PREFIX)/bin $(DESTDIR)$(PREFIX)/libexec
	install -m644 tuxjoy/*.py tuxjoy/*.svg $(APP)/
	install -m644 tuxjoy/devices/*.py tuxjoy/devices/*.json tuxjoy/devices/*.svg $(APP)/devices/
	install -m644 tuxjoy/web/* $(APP)/web/
	sed 's|@datadir@|$(DATADIR)|' data/tuxjoy.in > $(DESTDIR)$(PREFIX)/bin/tuxjoy
	sed 's|@datadir@|$(DATADIR)|' data/tuxjoy-helper.in > $(DESTDIR)$(PREFIX)/libexec/tuxjoy-helper
	chmod 755 $(DESTDIR)$(PREFIX)/bin/tuxjoy $(DESTDIR)$(PREFIX)/libexec/tuxjoy-helper
	install -Dm644 data/$(ID).policy $(DESTDIR)$(DATADIR)/polkit-1/actions/$(ID).policy
	install -Dm644 data/$(ID).desktop $(DESTDIR)$(DATADIR)/applications/$(ID).desktop
	install -Dm644 data/$(ID).svg $(DESTDIR)$(DATADIR)/icons/hicolor/scalable/apps/$(ID).svg
	install -Dm644 data/$(ID).metainfo.xml $(DESTDIR)$(DATADIR)/metainfo/$(ID).metainfo.xml
	install -Dm644 data/tuxjoy.1 $(DESTDIR)$(DATADIR)/man/man1/tuxjoy.1

# The website runs the same page, with the simulated device
site:
	rm -rf docs/app; mkdir -p docs/app
	cp tuxjoy/web/* tuxjoy/devices/*.svg docs/app/

dist:
	mkdir -p dist
	tar czf dist/tuxjoy-$(VERSION).tar.gz --exclude=__pycache__ --transform 's|^|tuxjoy-$(VERSION)/|' tuxjoy data tests packaging Makefile LICENSE README.md README.pt-BR.md CHANGELOG.md

deb: ; packaging/deb.sh $(VERSION)
rpm: dist ; packaging/rpm.sh $(VERSION)
clean: ; rm -rf dist build
