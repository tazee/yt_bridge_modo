#python

'''

YT-Bridge for Modo

Copyright (C) 2026 Yoshiaki Tazaki All Rights Reserved

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU General Public License for more details.

You should have received a copy of the GNU General Public License
along with this program.  If not, see <http://www.gnu.org/licenses/>.
'''

import lx
import lxu.command

class BridgeImport(lxu.command.BasicCommand):

    def __init__(self):
        lx.out("YT-Bridge Import: initializing")
        lxu.command.BasicCommand.__init__(self)

    def cmd_Flags(self):
        return lx.symbol.fCMD_MODEL | lx.symbol.fCMD_UNDO

    def basic_Enable(self, msg):
        return True

    def cmd_Interact(self):
        pass

    def basic_Execute(self, msg, flags):
        format = lx.eval("yt_bridge.settings format:?")
        lx.out(f"YT-Bridge: Import scene to clipboard {format}")

    def cmd_Query(self, index, vaQuery):
        lx.notimpl()


lx.bless(BridgeImport, "yt_bridge.import")
