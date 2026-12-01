class _Objects(object):
    Count = 3


class _Doc(object):
    Name = "test.3dm"
    Path = ""
    ModelUnitSystem = "Meters"
    ModelAbsoluteTolerance = 0.001
    Objects = _Objects()

    def WriteFile(self, path, opts):
        open(path, "w").write("3dm")
        return True


doc = _Doc()
sticky = {}
