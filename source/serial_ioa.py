import time
import pmt
from gnuradio import gr
import numpy as np
import threading
import serial
import re
from collections import deque

class IOA_source(gr.sync_block):
    """
    A simple Python source block template.
    Outputs floats continuously.
    """

    def __init__(self):
        # input signature: no input
        # output signature: 1 float32 output
        gr.sync_block.__init__(
            self,
            name="IOA source",
            in_sig=None,
            out_sig=[np.float32]
        )

        self.message_port_register_out(pmt.intern("log"))

        self.prot_match = re.compile(rb"#815a#((?:\-?[0-9]+\.[0-9]+,){20})#518a#")

        self.value = deque()


    def start(self):
        self.running = True
        self.th_sync = threading.Thread(target=self.th_get_data,daemon=True)
        self.th_sync.start()
        self.message_port_pub(pmt.intern("log"),pmt.intern("init start"))
        return super(IOA_source, self).start()


    def stop(self):
        self.running = False
        super(IOA_source, self).stop()

    def work(self, input_items, output_items):
        """
        output_items: list with 1 numpy array for float32 output
        """
        out = output_items[0]
        len_value = len(self.value)
        len_out = len(out)
        print(len_value)
        if len_value > 0 :
            if len_value < len_out :
                for i in range(len_value):
                    out[i] = self.value.popleft()
                return len_value
            else:
                for i in range(len_out):
                    out[i] = self.value.popleft()
                return len_out
        else :
            return 0

    def th_get_data(self):
        self.com = serial.Serial("COM4", baudrate=512000,timeout=0)
        resbuf = b''
        while self.running :
            try :
                match_end = 0
                resbuf += self.com.readall()
                for match in self.prot_match.finditer(resbuf) :
                    data_list = match.group(1).split(b",")[:-1]
                    data_list = [float(i) for i in data_list]
                    match_end = match.end()
                    self.value.extend(data_list)
                resbuf = resbuf[match_end:]

            except Exception as e :
                self.message_port_pub(pmt.intern("log"), pmt.intern("error:{}".format(e)))
            time.sleep(0.05)
        pass
