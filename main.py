# SPDX-License-Identifier: MIT
# Copyright (c) 2020 Henrik Blidh
# Copyright (c) 2022-2023 The Pybricks Authors

"""
Example program for computer-to-hub communication.

Requires Pybricks firmware >= 3.3.0.
"""

import asyncio
import time, sys
import requests
from contextlib import suppress
from datetime import datetime, timedelta
from bleak import BleakScanner, BleakClient

PYBRICKS_COMMAND_EVENT_CHAR_UUID = "c5f50002-8280-46da-89f4-6d8051e4aeef"

# Replace this with the name of your hub if you changed
# it when installing the Pybricks firmware.
HUB_NAME = "Pybricks Hub"

launches = [];

def fetchLaunches():
    global launches
    print("Recovering next 10 launches...")
    api_url = "https://lldev.thespacedevs.com/2.3.0/launches/upcoming/?mode=list&limit=10&ordering=net"
    response = requests.get(api_url)
    launches = response.json().get("results", [])
    # launches = [
    #     {
    #         "name": "Lancement passé (ignoré)",
    #         "net": "2026-02-20T10:00:00Z",
    #     },
    #     {
    #         "name": "Lancement passé (ignoré)",
    #         "net": "2026-02-20T12:00:00Z",
    #     },
    #     {
    #         "name": "Lancement passé (ignoré)",
    #         "net": "2026-02-20T14:00:00Z",
    #     },
    #     {
    #         "name": "Lancement dans 0.7 minutes",
    #         "net": (datetime.now() + timedelta(minutes=0.03)).isoformat() + "Z",
    #     },
    #     {
    #         "name": "Lancement dans 0.8 heure",
    #         "net": (datetime.now() + timedelta(hours=0.04)).isoformat() + "Z",
    #     },
    # ]
    print(f"{len(launches)} launches recovered.")


def parse_launch_time(launch_time_str):
    # Convertit une chaîne ISO 8601 en timestamp (ex: "2026-02-25T14:30:00Z")
    return datetime.fromisoformat(launch_time_str.replace("Z", "+00:00")).timestamp()


async def main():
    main_task = asyncio.current_task()

    def handle_disconnect(_):
        print("Hub was disconnected.")

        # If the hub disconnects before this program is done,
        # cancel this program so it doesn't get stuck waiting
        # forever.
        if not main_task.done():
            main_task.cancel()

    ready_event = asyncio.Event()

    def handle_rx(_, data: bytearray):
        if data[0] == 0x01:  # "write stdout" event (0x01)
            payload = data[1:]

            if payload == b"rdy":
                print("Ready event received !")
                ready_event.set()
            else:
                print("Received:", payload)

    # Do a Bluetooth scan to find the hub.
    device = await BleakScanner.find_device_by_name(HUB_NAME)

    if device is None:
        print(f"could not find hub with name: {HUB_NAME}")
        return

    # Connect to the hub.
    async with BleakClient(device, handle_disconnect) as client:

        # Subscribe to notifications from the hub.
        await client.start_notify(PYBRICKS_COMMAND_EVENT_CHAR_UUID, handle_rx)

        # Shorthand for sending some data to the hub.
        async def send(data):
            print(f"send {data}")
            try:
                # Waiting for "rdy" signal during 10 secs
                await asyncio.wait_for(ready_event.wait(), timeout=10.0)
            except asyncio.TimeoutError:
                print("Timeout: Hub did not responded. Following execution ...")
                return  # exit function if hub do not answer

            ready_event.clear()
            try:
                await client.write_gatt_char(
                    PYBRICKS_COMMAND_EVENT_CHAR_UUID,
                    b"\x06" + data,
                    response=True
                )
            except Exception as e:
                print(f"Erreur lors de l'envoi de la commande: {e}")


        # Tell user to start program on the hub.
        print("Start the program on the hub now with the button.")
        fetchLaunches()

        while True:
            try:
                time.sleep(5);
                print("Vérification des lancements à venir...")

                if not launches:
                    print("Aucun lancement en mémoire, relance de la récupération...")
                    fetchLaunches()
                    continue

                for launch in launches[:]:  # Reading a copy of launches array
                    launch_time = parse_launch_time(launch['net'])
                    diff = (launch_time - time.time()) / 60
                    print(f"Check {launch['name']} launch scheduled for {launch['net']}")
                    print(f"=> In {diff:.2f} minutes")

                    if diff < 1:  # If launch is in less than 1 minute
                        print(f"Launch start: {launch['name']} in {diff:.2f} minutes")
                        launches.remove(launch)  # Remove launch from waiting list
                        await send(b"fwd") # Go up for 7sec
                        time.sleep(10) # 7 + 3sec breaking time
                        await send(b"rev") # Go down for 6sec
                        time.sleep(9) # 6 + 3sec breaking time
                        await send(b"stp") # stop motor
                        print("Lancement terminé")
            except KeyboardInterrupt:
                print("Bye");
                await send(b"bye")
                sys.exit()

        print("done.")

    # Hub disconnects here when async with block exits.


# Run the main async program.
if __name__ == "__main__":
    with suppress(asyncio.CancelledError):
        asyncio.run(main())
