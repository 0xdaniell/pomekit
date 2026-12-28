@_spi(PluginMessage) import SwiftCompilerPluginMessageHandling
import SwiftSyntaxMacros

protocol CompilerPlugin {
    init()
    var providingMacros: [Macro.Type] { get }
}

enum RegistrationError: Error {
    case unknownType(String)
}

private struct Provider: PluginProvider {
    let providingMacros: [Macro.Type]

    func resolveMacro(moduleName: String, typeName: String) throws -> Macro.Type {
        let wanted = moduleName + "." + typeName
        guard let implementation = providingMacros.first(where: { String(reflecting: $0) == wanted }) else {
            throw RegistrationError.unknownType(wanted)
        }
        return implementation
    }
}

extension CompilerPlugin {
    static func main() throws {
        let channel = try StandardIOMessageConnection()
        try CompilerPluginMessageListener(connection: channel, provider: Provider(providingMacros: Self().providingMacros)).main()
    }
}
