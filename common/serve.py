"""Start an existing service locally or on a container's network interface."""
import argparse
import importlib

from common.runtime import CONFIG, SERVICE_PARTS


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('service', choices=SERVICE_PARTS)
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--port', type=int, help='Optional isolated test/profiling port')
    args = parser.parse_args()
    # Select the existing student's factory; each process runs only one service.
    module = importlib.import_module(SERVICE_PARTS[args.service] + '.app')
    app = module.create_app(args.service)
    app.run(host=args.host, port=args.port or CONFIG['ports'][args.service], debug=False)


if __name__ == '__main__':
    main()
