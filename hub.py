from pybricks.hubs import CityHub
from pybricks.pupdevices import Motor
from pybricks.parameters import Color, Port
from pybricks.tools import wait

# Standard MicroPython modules
from usys import stdin, stdout
from uselect import poll

hub = CityHub()
# Disable the stop button.
hub.system.set_stop_button(None)
motor = Motor(Port.A)

lastCommand = None
motorStalled = False
# overridedCommand = b"rev"
overridedCommand = None

def down():
    print("hmm... maybe next time finally")
    hub.light.on(Color.YELLOW)
    if(motor.stalled() == False):
        motor.run_time(800, 6000) # descendre

def up():
    print("going to the mooooon")
    hub.light.on(Color.ORANGE)
    if(motor.stalled() == False):
        motor.run_time(-800, 7000) # monter

def handleCmd(cmd):
    global motorStalled
    global lastCommand
    angle = motor.angle()
    if(motorStalled == True and lastCommand and cmd == lastCommand):
        print("Motor locked")
    else:
        if (motor.stalled() == True):
            print("stop motor")
            motor.stop()
            motorStalled = True
        if cmd == b"fwd":
            up()
        elif cmd == b"rev":
            down()
        elif cmd == b"stp":
            motor.stop()
        elif cmd == b"bye":
            hub.system.shutdown()
        else:
            hub.light.on(Color.BROWN)
            wait(3000)
            keyboard.poll()
        lastCommand = cmd

# Optional: Register stdin for polling. This allows
# you to wait for incoming data without blocking.
keyboard = poll()
keyboard.register(stdin)

while True:

    # Let the remote program know we are ready for a command.
    stdout.buffer.write(b"rdy")
    hub.light.on(Color.GREEN)
    wait(1000)

    if(overridedCommand is not None):
        handleCmd(overridedCommand)
    else:
        # Check available input. If nothing, slow down while loop with wait()
        while not keyboard.poll(0):
            stdout.buffer.write(b"rdy")
            # hub.light.blink(Color.RED, [100, 100])
            wait(1000)

        # Read three bytes.
        cmd = stdin.buffer.read(3)
        stdout.buffer.write(cmd)
        handleCmd(cmd)