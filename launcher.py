"""Entry point shared by packaged desktop app and its isolated core host."""
import sys

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--xbox-one-worker':
        del sys.argv[1]
        from emulator_frontend.xbox_one_backend import main
        sys.exit(main())
    if len(sys.argv) > 1 and sys.argv[1] == '--vulkan-queue-test':
        from emulator_frontend.vulkan_queue import main
        main()
        sys.exit(0)
    if len(sys.argv) > 1 and sys.argv[1] == '--vulkan-surface-test':
        from emulator_frontend.vulkan_surface import main
        main()
        sys.exit(0)
    if len(sys.argv) > 1 and sys.argv[1] == '--vulkan-present-test':
        from emulator_frontend.vulkan_surface import run_surface_test
        import json
        print(json.dumps(run_surface_test(present=True)))
        sys.exit(0)
    if len(sys.argv) > 1 and sys.argv[1] == '--vulkan-probe':
        from emulator_frontend.vulkan_probe import main
        main()
        sys.exit(0)
    if len(sys.argv) > 1 and sys.argv[1] == '--host':
        del sys.argv[1]
        from emulator_frontend.libretro_host import main
        sys.exit(main())
    from emulator_frontend.app import main
    main()
